"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type {
  AppearanceProfile,
  BodyModelResponse,
  BodyProportions,
  GarmentArchetype,
  TryOnFitZone,
} from "@/types/commerce";

interface ThreeTryOnCanvasProps {
  proportions: BodyProportions;
  missingFields: string[];
  archetype: GarmentArchetype;
  supports3D: boolean;
  fitClassification: string;
  colorHex: string;
  selectedSize?: string | null;
  fitZones: TryOnFitZone[];
  productName: string;
  fallbackImageUrl?: string | null;
  limitationNote: string;
  appearance?: AppearanceProfile;
  garmentTextureUrl?: string | null;
  garmentGlbUrl?: string | null;
  reconstructedGlbUrl?: string | null;
  reconstructionQuality?: BodyModelResponse["reconstruction_quality"];
  comparisonMode?: "AFTER" | "BEFORE";
  compact?: boolean;
}

type CameraPreset = "FRONT" | "THREE_QUARTER" | "SIDE" | "REAR";

const PRESET_YAW: Record<CameraPreset, number> = {
  FRONT: 0,
  THREE_QUARTER: 0.52,
  SIDE: Math.PI / 2,
  REAR: Math.PI,
};

function buildLatheTorso(
  chestR: number,
  waistR: number,
  hipR: number,
  torsoH: number,
  radialSegments = 36
): THREE.LatheGeometry {
  const pts: THREE.Vector2[] = [
    new THREE.Vector2(hipR * 0.86, 0),
    new THREE.Vector2(hipR, torsoH * 0.1),
    new THREE.Vector2(hipR * 0.96, torsoH * 0.24),
    new THREE.Vector2(waistR, torsoH * 0.44),
    new THREE.Vector2(waistR * 1.03, torsoH * 0.55),
    new THREE.Vector2(chestR * 0.98, torsoH * 0.72),
    new THREE.Vector2(chestR, torsoH * 0.84),
    new THREE.Vector2(chestR * 0.82, torsoH * 0.95),
    new THREE.Vector2(chestR * 0.36, torsoH),
  ];
  return new THREE.LatheGeometry(pts, radialSegments);
}

function buildLimbGeometry(
  topR: number,
  midR: number,
  botR: number,
  length: number
): THREE.LatheGeometry {
  const pts: THREE.Vector2[] = [
    new THREE.Vector2(botR * 0.85, 0),
    new THREE.Vector2(botR, length * 0.08),
    new THREE.Vector2(midR, length * 0.52),
    new THREE.Vector2(topR, length * 0.92),
    new THREE.Vector2(topR * 0.75, length),
  ];
  return new THREE.LatheGeometry(pts, 22);
}

export function ThreeTryOnCanvas({
  proportions,
  missingFields,
  archetype,
  supports3D,
  fitClassification,
  colorHex,
  selectedSize,
  fitZones,
  productName,
  fallbackImageUrl,
  limitationNote,
  appearance,
  garmentTextureUrl,
  garmentGlbUrl,
  reconstructedGlbUrl,
  reconstructionQuality,
  comparisonMode = "AFTER",
  compact = false,
}: ThreeTryOnCanvasProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const targetYawRef = useRef<number>(PRESET_YAW.THREE_QUARTER);
  const currentYawRef = useRef<number>(PRESET_YAW.THREE_QUARTER);
  const targetZoomRef = useRef<number>(2.85);
  const currentZoomRef = useRef<number>(2.85);
  const autoSpinRef = useRef<boolean>(false);

  const [preset, setPreset] = useState<CameraPreset>("THREE_QUARTER");
  const [autoSpin, setAutoSpin] = useState(false);
  const [webglError, setWebglError] = useState<string | null>(null);

  const isBefore = comparisonMode === "BEFORE";

  const activeProportions = useMemo(() => {
    if (isBefore) {
      return {
        height_cm: 176,
        shoulder_cm: 44.5,
        chest_cm: 96,
        waist_cm: 80,
        hip_cm: 96,
        inseam_cm: 79,
        arm_length_cm: 61,
      };
    }
    return {
      height_cm: proportions.height_cm ?? 177,
      shoulder_cm: proportions.shoulder_cm ?? 45.5,
      chest_cm: proportions.chest_cm ?? 97,
      waist_cm: proportions.waist_cm ?? 81,
      hip_cm: proportions.hip_cm ?? 97,
      inseam_cm: proportions.inseam_cm ?? 80,
      arm_length_cm: proportions.arm_length_cm ?? 62,
    };
  }, [isBefore, proportions]);

  const skinHex = isBefore ? "#cfc7bc" : appearance?.complexion_hex || "#c89673";
  const hairHex = isBefore ? "#aba398" : appearance?.hair_hex || "#261f1b";
  const hairStyle = isBefore ? "SHORT_TAPER" : appearance?.hair_style || "SHORT_TAPER";

  useEffect(() => {
    autoSpinRef.current = autoSpin;
  }, [autoSpin]);

  const handleSelectPreset = (next: CameraPreset) => {
    setPreset(next);
    setAutoSpin(false);
    targetYawRef.current = PRESET_YAW[next];
  };

  useEffect(() => {
    if (!supports3D || !mountRef.current) return;

    const container = mountRef.current;
    const width = container.clientWidth || 560;
    const height = container.clientHeight || 520;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      queueMicrotask(() =>
        setWebglError("WebGL rendering is unavailable in this browser.")
      );
      return;
    }

    queueMicrotask(() => setWebglError(null));
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#f5f1ea");

    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 30);
    camera.position.set(0, 1.05, targetZoomRef.current);

    // Studio three-point lighting
    const hemi = new THREE.HemisphereLight("#fffaf2", "#cfc6b8", 1.15);
    scene.add(hemi);

    const keyLight = new THREE.DirectionalLight("#fff6eb", 1.45);
    keyLight.position.set(2.4, 3.6, 2.8);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight("#e6ecf5", 0.75);
    rimLight.position.set(-2.5, 2.2, -2.2);
    scene.add(rimLight);

    const fillLight = new THREE.DirectionalLight("#f7efe4", 0.45);
    fillLight.position.set(-1.6, 1.1, 2.0);
    scene.add(fillLight);

    // Ground turntable & studio floor
    const floorGeo = new THREE.CircleGeometry(1.4, 48);
    const floorMat = new THREE.MeshStandardMaterial({
      color: "#ebe4d8",
      roughness: 0.92,
      metalness: 0.02,
    });
    const floor = new THREE.Mesh(floorGeo, floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const ringGeo = new THREE.RingGeometry(0.54, 0.56, 64);
    const ringMat = new THREE.MeshBasicMaterial({
      color: "#b7ab99",
      side: THREE.DoubleSide,
    });
    const pedestalRing = new THREE.Mesh(ringGeo, ringMat);
    pedestalRing.rotation.x = -Math.PI / 2;
    pedestalRing.position.y = 0.002;
    scene.add(pedestalRing);

    // Root avatar group
    const avatarGroup = new THREE.Group();
    scene.add(avatarGroup);
    const proceduralBodyGroup = new THREE.Group();
    avatarGroup.add(proceduralBodyGroup);
    const proceduralGarmentGroup = new THREE.Group();
    avatarGroup.add(proceduralGarmentGroup);

    container.removeAttribute("data-mhr-glb-loaded");
    container.removeAttribute("data-garment-glb-loaded");
    container.setAttribute("data-garment-size", selectedSize || "");

    // If customer has an actual Meta MHR reconstructed .glb, load it instead of procedural body
    if (!isBefore && reconstructedGlbUrl) {
      fetch(reconstructedGlbUrl, { credentials: "include" })
        .then((res) => (res.ok ? res.arrayBuffer() : Promise.reject(new Error("GLB fetch failed"))))
        .then((buf) => {
          const loader = new GLTFLoader();
          loader.parse(
            buf,
            "",
            (gltf) => {
              proceduralBodyGroup.visible = false;
              container.setAttribute("data-mhr-glb-loaded", "true");
              gltf.scene.traverse((obj) => {
                if ((obj as THREE.Mesh).isMesh) {
                  const mesh = obj as THREE.Mesh;
                  mesh.geometry.computeVertexNormals();
                  mesh.castShadow = true;
                  mesh.receiveShadow = true;
                  if (mesh.material && "color" in mesh.material) {
                    (mesh.material as THREE.MeshStandardMaterial).color.set(skinHex);
                  }
                }
              });
              avatarGroup.add(gltf.scene);
            },
            () => {
              // Keep procedural fallback only if GLB parse fails
            }
          );
        })
        .catch(() => {
          // Keep procedural fallback if fetch fails
        });
    }

    // Scale human dimensions realistically (1 unit = 1 meter)
    const hScale = activeProportions.height_cm / 177;
    const legH = (activeProportions.inseam_cm / 100) * 1.02;
    const torsoH = 0.54 * hScale;
    const hipY = legH;
    const shoulderY = hipY + torsoH * 0.87;

    const chestR = (activeProportions.chest_cm / (2 * Math.PI)) / 100 * 1.18;
    const waistR = (activeProportions.waist_cm / (2 * Math.PI)) / 100 * 1.12;
    const hipR = (activeProportions.hip_cm / (2 * Math.PI)) / 100 * 1.15;
    const shoulderHalf = Math.max(0.18, (activeProportions.shoulder_cm / 100) * 0.46);
    const armLen = (activeProportions.arm_length_cm / 100) * 0.94;

    const skinMat = new THREE.MeshStandardMaterial({
      color: skinHex,
      roughness: isBefore ? 0.85 : 0.62,
      metalness: 0.02,
    });

    const hairMat = new THREE.MeshStandardMaterial({
      color: hairHex,
      roughness: 0.78,
      metalness: 0.04,
    });

    const baseUnderMat = new THREE.MeshStandardMaterial({
      color: isBefore ? "#b8b0a4" : "#2b2825",
      roughness: 0.86,
      metalness: 0.03,
    });

    // 1. Torso (flattened slightly front-to-back for human anatomy)
    const torsoGeo = buildLatheTorso(chestR, waistR, hipR, torsoH);
    const torsoMesh = new THREE.Mesh(torsoGeo, skinMat);
    torsoMesh.position.y = hipY;
    torsoMesh.scale.set(1.16, 1, 0.78);
    torsoMesh.castShadow = true;
    torsoMesh.receiveShadow = true;
    proceduralBodyGroup.add(torsoMesh);

    // Subtle tailored base shorts/briefs when showing bare legs/torso
    const pelvisGeo = buildLatheTorso(waistR * 1.01, waistR * 1.01, hipR * 1.03, torsoH * 0.34);
    const pelvisMesh = new THREE.Mesh(pelvisGeo, baseUnderMat);
    pelvisMesh.position.y = hipY - 0.02;
    pelvisMesh.scale.set(1.17, 1, 0.8);
    proceduralBodyGroup.add(pelvisMesh);

    // 2. Neck & Sculpted Head
    const neckH = 0.095 * hScale;
    const neckGeo = buildLimbGeometry(0.056, 0.053, 0.064, neckH);
    const neckMesh = new THREE.Mesh(neckGeo, skinMat);
    neckMesh.position.y = hipY + torsoH * 0.96;
    neckMesh.castShadow = true;
    proceduralBodyGroup.add(neckMesh);

    const headGroup = new THREE.Group();
    headGroup.position.y = hipY + torsoH * 0.96 + neckH + 0.088 * hScale;
    proceduralBodyGroup.add(headGroup);

    const craniumGeo = new THREE.SphereGeometry(0.092 * hScale, 28, 24);
    const cranium = new THREE.Mesh(craniumGeo, skinMat);
    cranium.scale.set(0.84, 1.08, 0.94);
    cranium.castShadow = true;
    headGroup.add(cranium);

    const jawGeo = new THREE.CylinderGeometry(0.068 * hScale, 0.044 * hScale, 0.075 * hScale, 20);
    const jaw = new THREE.Mesh(jawGeo, skinMat);
    jaw.position.set(0, -0.048 * hScale, 0.012 * hScale);
    jaw.scale.set(0.9, 1, 0.88);
    headGroup.add(jaw);

    const noseGeo = new THREE.ConeGeometry(0.013 * hScale, 0.036 * hScale, 12);
    const nose = new THREE.Mesh(noseGeo, skinMat);
    nose.position.set(0, -0.008 * hScale, 0.086 * hScale);
    nose.rotation.x = Math.PI * 0.42;
    headGroup.add(nose);

    [-1, 1].forEach((side) => {
      const earGeo = new THREE.SphereGeometry(0.018 * hScale, 12, 12);
      const ear = new THREE.Mesh(earGeo, skinMat);
      ear.scale.set(0.45, 1, 0.65);
      ear.position.set(side * 0.078 * hScale, -0.006 * hScale, 0.0);
      headGroup.add(ear);
    });

    // Hair style geometry
    if (!isBefore) {
      const hairCapGeo = new THREE.SphereGeometry(
        0.096 * hScale,
        24,
        18,
        0,
        Math.PI * 2,
        0,
        hairStyle === "BUZZ" ? Math.PI * 0.48 : Math.PI * 0.56
      );
      const hairCap = new THREE.Mesh(hairCapGeo, hairMat);
      hairCap.scale.set(0.86, 1.06, 0.96);
      hairCap.position.set(0, 0.008 * hScale, -0.004 * hScale);
      headGroup.add(hairCap);

      if (hairStyle === "TEXTURED_CROP" || hairStyle === "SIDE_PART" || hairStyle === "LONG_SWEPT") {
        const crownGeo = new THREE.SphereGeometry(0.072 * hScale, 20, 14);
        const crown = new THREE.Mesh(crownGeo, hairMat);
        crown.scale.set(
          hairStyle === "SIDE_PART" ? 0.98 : 1.05,
          hairStyle === "LONG_SWEPT" ? 0.65 : 0.45,
          1.12
        );
        crown.position.set(
          hairStyle === "SIDE_PART" ? 0.012 * hScale : 0,
          0.072 * hScale,
          0.01 * hScale
        );
        headGroup.add(crown);
      }
      if (hairStyle === "LONG_SWEPT") {
        const backHairGeo = new THREE.CylinderGeometry(0.072 * hScale, 0.064 * hScale, 0.09 * hScale, 18);
        const backHair = new THREE.Mesh(backHairGeo, hairMat);
        backHair.position.set(0, -0.028 * hScale, -0.042 * hScale);
        headGroup.add(backHair);
      }
    }

    // 3. Arms (shoulder deltoid + upper arm + forearm + hand)
    [-1, 1].forEach((side) => {
      const shoulderJoint = new THREE.Mesh(
        new THREE.SphereGeometry(0.048 * hScale, 16, 16),
        skinMat
      );
      shoulderJoint.position.set(side * shoulderHalf, shoulderY, 0);
      proceduralBodyGroup.add(shoulderJoint);

      const upperArmLen = armLen * 0.52;
      const foreArmLen = armLen * 0.48;

      const armGroup = new THREE.Group();
      armGroup.position.set(side * shoulderHalf, shoulderY, 0);
      armGroup.rotation.z = side * -0.09;
      proceduralBodyGroup.add(armGroup);

      const upperArm = new THREE.Mesh(
        buildLimbGeometry(0.044 * hScale, 0.039 * hScale, 0.035 * hScale, upperArmLen),
        skinMat
      );
      upperArm.position.y = -upperArmLen;
      upperArm.castShadow = true;
      armGroup.add(upperArm);

      const foreArm = new THREE.Mesh(
        buildLimbGeometry(0.035 * hScale, 0.03 * hScale, 0.024 * hScale, foreArmLen),
        skinMat
      );
      foreArm.position.y = -upperArmLen - foreArmLen;
      foreArm.castShadow = true;
      armGroup.add(foreArm);

      const hand = new THREE.Mesh(
        new THREE.SphereGeometry(0.026 * hScale, 14, 14),
        skinMat
      );
      hand.scale.set(0.7, 1.45, 0.55);
      hand.position.y = -upperArmLen - foreArmLen - 0.03 * hScale;
      armGroup.add(hand);
    });

    // 4. Legs & Studio Footwear
    const hipOffset = Math.max(0.092, hipR * 0.52);
    const thighLen = legH * 0.52;
    const calfLen = legH * 0.44;
    const shoeMat = new THREE.MeshStandardMaterial({
      color: isBefore ? "#9c9488" : "#1f1d1b",
      roughness: 0.55,
      metalness: 0.08,
    });

    [-1, 1].forEach((side) => {
      const thigh = new THREE.Mesh(
        buildLimbGeometry(0.072 * hScale, 0.062 * hScale, 0.049 * hScale, thighLen),
        skinMat
      );
      thigh.position.set(side * hipOffset, hipY - thighLen, 0);
      thigh.castShadow = true;
      proceduralBodyGroup.add(thigh);

      const calf = new THREE.Mesh(
        buildLimbGeometry(0.048 * hScale, 0.046 * hScale, 0.033 * hScale, calfLen),
        skinMat
      );
      calf.position.set(side * hipOffset, hipY - thighLen - calfLen, 0);
      calf.castShadow = true;
      proceduralBodyGroup.add(calf);

      const shoe = new THREE.Mesh(
        new THREE.CapsuleGeometry(0.038 * hScale, 0.09 * hScale, 8, 16),
        shoeMat
      );
      shoe.rotation.x = Math.PI / 2;
      shoe.scale.set(0.95, 1, 0.62);
      shoe.position.set(side * hipOffset, 0.025 * hScale, 0.032 * hScale);
      shoe.castShadow = true;
      proceduralBodyGroup.add(shoe);
    });

    // 5. Fitted Garment Asset (only in AFTER mode when supports3D)
    // Use selected colourway + procedural woven/knit micro-texture so studio backgrounds never wrap onto 3D geometry.
    const weaveCanvas = document.createElement("canvas");
    weaveCanvas.width = 64;
    weaveCanvas.height = 64;
    const wCtx = weaveCanvas.getContext("2d");
    if (wCtx) {
      wCtx.fillStyle = "#808080";
      wCtx.fillRect(0, 0, 64, 64);
      for (let y = 0; y < 64; y += 2) {
        for (let x = 0; x < 64; x += 2) {
          const v = (x + y) % 4 === 0 ? 152 : 108;
          wCtx.fillStyle = `rgb(${v},${v},${v})`;
          wCtx.fillRect(x, y, 2, 2);
        }
      }
    }
    const weaveTex = new THREE.CanvasTexture(weaveCanvas);
    weaveTex.wrapS = THREE.RepeatWrapping;
    weaveTex.wrapT = THREE.RepeatWrapping;
    weaveTex.repeat.set(14, 14);

    const garmentMat = new THREE.MeshStandardMaterial({
      color: colorHex || "#2e2e2c",
      bumpMap: weaveTex,
      bumpScale: 0.004,
      roughness: 0.78,
      metalness: 0.03,
      side: THREE.DoubleSide,
    });

    if (!isBefore && garmentGlbUrl && supports3D) {
      fetch(garmentGlbUrl, { credentials: "include" })
        .then((res) => (res.ok ? res.arrayBuffer() : Promise.reject(new Error("Garment GLB fetch failed"))))
        .then((buf) => {
          const gLoader = new GLTFLoader();
          gLoader.parse(
            buf,
            "",
            (gltf) => {
              proceduralGarmentGroup.visible = false;
              container.setAttribute("data-garment-glb-loaded", "true");
              gltf.scene.traverse((obj) => {
                if ((obj as THREE.Mesh).isMesh) {
                  const mesh = obj as THREE.Mesh;
                  mesh.geometry.computeVertexNormals();
                  mesh.castShadow = true;
                  mesh.receiveShadow = true;
                }
              });
              avatarGroup.add(gltf.scene);
            },
            () => {}
          );
        })
        .catch(() => {});
    }

    if (!isBefore && supports3D) {
      const ease = fitClassification.toLowerCase().includes("relaxed")
        ? 1.11
        : fitClassification.toLowerCase().includes("slim")
          ? 1.045
          : 1.075;

      const isTopArchetype =
        archetype === "TOPS_SHIRT" ||
        archetype === "TOPS_TEE" ||
        archetype === "TOPS_KNITWEAR" ||
        archetype === "OUTERWEAR" ||
        archetype === "UNDERWEAR_TOP";
      const isBottomArchetype =
        archetype === "TROUSERS" ||
        archetype === "DENIM" ||
        archetype === "UNDERWEAR_BOTTOM";
      const isFootwearArchetype =
        archetype === "FOOTWEAR_LOW" || archetype === "FOOTWEAR_BOOT";

      if (isTopArchetype) {
        const gTorso = buildLatheTorso(
          chestR * ease,
          waistR * ease * 1.04,
          hipR * ease,
          torsoH * (archetype === "OUTERWEAR" ? 1.04 : 0.96),
          40
        );
        const gMesh = new THREE.Mesh(gTorso, garmentMat);
        gMesh.position.y = hipY - (archetype === "OUTERWEAR" ? 0.05 : 0.01);
        gMesh.scale.set(1.18, 1, 0.82);
        gMesh.castShadow = true;
        proceduralGarmentGroup.add(gMesh);

        // Collar band
        const collar = new THREE.Mesh(
          new THREE.TorusGeometry(0.068 * hScale, 0.012 * hScale, 12, 28),
          garmentMat
        );
        collar.rotation.x = Math.PI / 2;
        collar.position.y = hipY + torsoH * 0.95;
        proceduralGarmentGroup.add(collar);

        // Sleeves pivoted cleanly from shoulder joint
        [-1, 1].forEach((side) => {
          const sleeveLen =
            archetype === "OUTERWEAR" ? armLen * 0.86 : armLen * 0.78;
          const sleeveGroup = new THREE.Group();
          sleeveGroup.position.set(side * shoulderHalf, shoulderY, 0);
          sleeveGroup.rotation.z = side * -0.09;
          proceduralGarmentGroup.add(sleeveGroup);

          const shoulderCap = new THREE.Mesh(
            new THREE.SphereGeometry(0.056 * hScale * ease, 16, 16),
            garmentMat
          );
          sleeveGroup.add(shoulderCap);

          const sleeve = new THREE.Mesh(
            buildLimbGeometry(
              0.056 * hScale * ease,
              0.048 * hScale * ease,
              0.041 * hScale * ease,
              sleeveLen
            ),
            garmentMat
          );
          sleeve.position.y = -sleeveLen;
          sleeve.castShadow = true;
          sleeveGroup.add(sleeve);
        });
      } else if (isBottomArchetype) {
        const waistBand = new THREE.Mesh(
          buildLatheTorso(waistR * 1.05, waistR * 1.05, hipR * 1.08, torsoH * 0.3),
          garmentMat
        );
        waistBand.position.y = hipY - 0.02;
        waistBand.scale.set(1.19, 1, 0.83);
        avatarGroup.add(waistBand);

        [-1, 1].forEach((side) => {
          const legShell = new THREE.Mesh(
            buildLimbGeometry(0.088 * ease, 0.074 * ease, 0.058 * ease, legH * 0.92),
            garmentMat
          );
          legShell.position.set(side * hipOffset, 0.055, 0);
          legShell.castShadow = true;
          avatarGroup.add(legShell);
        });
      } else if (isFootwearArchetype) {
        [-1, 1].forEach((side) => {
          const shoeShell = new THREE.Mesh(
            new THREE.CapsuleGeometry(0.044 * hScale, 0.1 * hScale, 10, 18),
            garmentMat
          );
          shoeShell.rotation.x = Math.PI / 2;
          shoeShell.scale.set(1, 1, 0.68);
          shoeShell.position.set(side * hipOffset, 0.028 * hScale, 0.034 * hScale);
          shoeShell.castShadow = true;
          avatarGroup.add(shoeShell);
        });
      } else if (archetype === "ACCESSORIES_BELT") {
        const belt = new THREE.Mesh(
          new THREE.TorusGeometry(waistR * 1.07, 0.015, 12, 36),
          garmentMat
        );
        belt.rotation.x = Math.PI / 2;
        belt.scale.set(1.15, 0.82, 1);
        belt.position.y = hipY + torsoH * 0.36;
        avatarGroup.add(belt);
      }

      // Subtle fit zone rings (tight / loose visual cues)
      fitZones.forEach((zone) => {
        if (zone.status !== "TIGHT" && zone.status !== "LOOSE") return;
        const zLower = zone.zone.toLowerCase();
        const yPos = zLower.includes("chest") || zLower.includes("shoulder")
          ? hipY + torsoH * 0.78
          : zLower.includes("waist")
            ? hipY + torsoH * 0.44
            : hipY + torsoH * 0.12;
        const rad = zLower.includes("chest")
          ? chestR * 1.24
          : zLower.includes("waist")
            ? waistR * 1.24
            : hipR * 1.24;
        const fRing = new THREE.Mesh(
          new THREE.TorusGeometry(rad, 0.004, 8, 40),
          new THREE.MeshBasicMaterial({
            color: zone.status === "TIGHT" ? "#b45309" : "#2563eb",
            transparent: true,
            opacity: 0.72,
          })
        );
        fRing.rotation.x = Math.PI / 2;
        fRing.scale.set(1.16, 0.82, 1);
        fRing.position.y = yPos;
        avatarGroup.add(fRing);
      });
    }

    // Pointer drag & wheel zoom
    let isDragging = false;
    let prevX = 0;

    const onPointerDown = (e: PointerEvent) => {
      isDragging = true;
      prevX = e.clientX;
      setAutoSpin(false);
    };
    const onPointerMove = (e: PointerEvent) => {
      if (!isDragging) return;
      const dx = e.clientX - prevX;
      prevX = e.clientX;
      targetYawRef.current += dx * 0.01;
    };
    const onPointerUp = () => {
      isDragging = false;
    };
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      targetZoomRef.current = Math.min(3.8, Math.max(1.85, targetZoomRef.current + e.deltaY * 0.002));
    };

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", onPointerUp);
    dom.addEventListener("wheel", onWheel, { passive: false });

    const onResize = () => {
      if (!container) return;
      const nw = container.clientWidth || width;
      const nh = container.clientHeight || height;
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    };
    window.addEventListener("resize", onResize);

    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      if (autoSpinRef.current) {
        targetYawRef.current += 0.008;
      }
      currentYawRef.current += (targetYawRef.current - currentYawRef.current) * 0.12;
      currentZoomRef.current += (targetZoomRef.current - currentZoomRef.current) * 0.12;
      avatarGroup.rotation.y = currentYawRef.current;
      camera.position.z = currentZoomRef.current;
      camera.lookAt(0, 0.96 * hScale, 0);
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      weaveTex.dispose();
      dom.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
      dom.removeEventListener("wheel", onWheel);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
    };
  }, [
    supports3D,
    activeProportions,
    archetype,
    fitClassification,
    colorHex,
    fitZones,
    skinHex,
    hairHex,
    hairStyle,
    garmentTextureUrl,
    garmentGlbUrl,
    reconstructedGlbUrl,
    selectedSize,
    isBefore,
  ]);

  if (!supports3D || webglError) {
    return (
      <div
        data-testid="tryon-2d-fallback"
        className="relative flex min-h-[480px] flex-col items-center justify-center rounded-xl border border-stone-200 bg-[#f5f1ea] p-8 text-center"
      >
        {fallbackImageUrl ? (
          <img
            src={fallbackImageUrl}
            alt={productName}
            className="mb-4 max-h-72 rounded-lg object-contain"
          />
        ) : null}
        <p className="text-xs uppercase tracking-[0.2em] text-stone-500">
          2D Editorial Reference
        </p>
        <h3 className="mt-1 font-serif text-xl text-stone-900">{productName}</h3>
        <p className="mt-2 max-w-md text-xs leading-relaxed text-stone-600">
          {webglError || limitationNote}
        </p>
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden rounded-xl border border-stone-200 bg-[#f5f1ea]">
      {/* Top HUD */}
      <div className="pointer-events-none absolute left-4 right-4 top-4 z-10 flex flex-wrap items-start justify-between gap-2">
        <div className="pointer-events-auto rounded-lg bg-white/90 px-3 py-2 shadow-sm backdrop-blur-sm">
          <p className="text-[10px] font-medium uppercase tracking-[0.18em] text-stone-500">
            {isBefore
              ? "Before · Baseline Reference"
              : "After · Personalised Digital Human"}
          </p>
          <p className="text-xs font-medium text-stone-900">
            {isBefore
              ? "Neutral 176 cm Studio Proportions"
              : `${productName}${selectedSize ? ` · Size ${selectedSize}` : ""}`}
          </p>
          {!isBefore && appearance && (
            <p className="mt-0.5 text-[11px] text-stone-600">
              Complexion: {appearance.complexion_label} (
              {appearance.is_confirmed ? "Confirmed" : "Preview"})
            </p>
          )}
          {!isBefore && reconstructedGlbUrl && (
            <p data-testid="mhr-glb-badge" className="mt-0.5 text-[10px] font-medium text-emerald-800">
              Meta MHR Reconstructed Mesh
              {reconstructionQuality?.vertices
                ? ` · ${reconstructionQuality.vertices.toLocaleString()} vertices`
                : ""}
            </p>
          )}
          {!isBefore && garmentGlbUrl && (
            <p data-testid="garment-glb-badge" className="mt-0.5 text-[10px] font-medium text-stone-700">
              Garment Asset · Size {selectedSize || "M"}
            </p>
          )}
        </div>

        <div className="pointer-events-auto flex flex-wrap gap-1.5">
          {(["FRONT", "THREE_QUARTER", "SIDE", "REAR"] as CameraPreset[]).map((p) => (
            <button
              key={p}
              type="button"
              data-testid={
                p === "SIDE"
                  ? "tryon-view-side"
                  : p === "REAR"
                    ? "tryon-view-rear"
                    : undefined
              }
              onClick={() => handleSelectPreset(p)}
              className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                preset === p && !autoSpin
                  ? "bg-stone-900 text-white"
                  : "bg-white/90 text-stone-700 hover:bg-white"
              }`}
            >
              {p === "THREE_QUARTER"
                ? "3/4"
                : p.charAt(0) + p.slice(1).toLowerCase()}
            </button>
          ))}
          <button
            type="button"
            data-testid="tryon-view-360"
            aria-pressed={autoSpin}
            onClick={() => setAutoSpin((v) => !v)}
            className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
              autoSpin
                ? "bg-stone-900 text-white"
                : "bg-white/90 text-stone-700 hover:bg-white"
            }`}
          >
            {autoSpin ? "Pause 360°" : "360° Spin"}
          </button>
        </div>
      </div>

      {/* Three.js Canvas Mount */}
      <div
        ref={mountRef}
        data-testid="tryon-webgl-canvas"
        data-view-preset={preset.toLowerCase()}
        className={`${compact ? "h-[340px]" : "h-[520px]"} w-full cursor-grab active:cursor-grabbing`}
      />

      {/* Bottom Limitation & Missing Fields Strip */}
      <div className="border-t border-stone-200 bg-white/85 px-4 py-2.5 text-[11px] text-stone-600">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>Drag to rotate · Scroll to zoom · {fitClassification}</span>
          {missingFields.length > 0 && !isBefore && (
            <span className="text-amber-700">
              Using baseline defaults for: {missingFields.join(", ")}
            </span>
          )}
        </div>
        <p className="mt-1 text-[10px] text-stone-500">{limitationNote}</p>
      </div>
    </div>
  );
}
