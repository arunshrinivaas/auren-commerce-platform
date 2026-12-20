"use client";

import { useRef, useState } from "react";
import { commerceApi } from "@/lib/api-client";
import type { BodyModelResponse } from "@/types/commerce";

type CaptureMode = "GUIDED_VIDEO" | "PHOTO_FALLBACK";
type CaptureAngle = "FRONT" | "LEFT_SIDE" | "RIGHT_SIDE" | "REAR" | "TURNAROUND_360";

const ALL_ANGLES: { key: CaptureAngle; label: string; hint: string }[] = [
  { key: "FRONT", label: "Front", hint: "Stand 2m back, arms slightly away from sides" },
  { key: "LEFT_SIDE", label: "Left Side", hint: "Turn 90° left for torso depth & posture" },
  { key: "RIGHT_SIDE", label: "Right Side", hint: "Turn 90° right for profile symmetry" },
  { key: "REAR", label: "Rear", hint: "Face away briefly for shoulder & back width" },
  { key: "TURNAROUND_360", label: "360° Turn", hint: "Slow steady full turn in even lighting" },
];

interface DigitalHumanCapturePanelProps {
  bodyModel: BodyModelResponse;
  onUpdated: (next: BodyModelResponse) => void;
  onGrantCameraConsent: () => Promise<void>;
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Failed to read uploaded image."));
    reader.readAsDataURL(file);
  });
}

export function DigitalHumanCapturePanel({
  bodyModel,
  onUpdated,
  onGrantCameraConsent,
}: DigitalHumanCapturePanelProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const [captureMode, setCaptureMode] = useState<CaptureMode>("GUIDED_VIDEO");
  const [heightCm, setHeightCm] = useState<number>(
    bodyModel.proportions.height_cm ?? 178
  );
  const [activeAngle, setActiveAngle] = useState<CaptureAngle>("FRONT");
  const [capturedFrames, setCapturedFrames] = useState<
    Partial<Record<CaptureAngle, string>>
  >({});

  const [cameraActive, setCameraActive] = useState(false);
  const [lightingScore, setLightingScore] = useState<number | null>(null);
  const [confirmOverwrite, setConfirmOverwrite] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const hasConsent =
    bodyModel.measurement_storage_consent && bodyModel.camera_proportion_consent;

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setErrorMsg(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 800 } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraActive(true);
      setStatusMsg(
        `Camera active. Align your ${activeAngle.replace("_", " ")} pose and capture each angle.`
      );
    } catch {
      setErrorMsg(
        "Camera permission unavailable in this browser. Switch to Photo Fallback to upload Front, Side, and Rear views."
      );
    }
  };

  const captureLiveAngleFrame = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !cameraActive) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = video.videoWidth || 640;
    const h = video.videoHeight || 480;
    canvas.width = w;
    canvas.height = h;
    ctx.drawImage(video, 0, 0, w, h);

    const imgData = ctx.getImageData(0, 0, w, h).data;
    let lumaSum = 0;
    const step = 16;
    let count = 0;
    for (let i = 0; i < imgData.length; i += 4 * step) {
      lumaSum += (0.299 * imgData[i] + 0.587 * imgData[i + 1] + 0.114 * imgData[i + 2]) / 255;
      count += 1;
    }
    const luma = Number((lumaSum / Math.max(1, count)).toFixed(2));
    setLightingScore(luma);
    if (luma < 0.22) {
      setErrorMsg("Lighting too dim (< 22%). Move to even indoor lighting before capturing.");
      return;
    }

    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
    setCapturedFrames((prev) => ({ ...prev, [activeAngle]: dataUrl }));
    setErrorMsg(null);
    setStatusMsg(`Captured ${activeAngle.replace("_", " ")} frame (${Math.round(luma * 100)}% lighting).`);
  };

  const handlePhotoUpload = async (angle: CaptureAngle, file: File | null) => {
    if (!file) return;
    setErrorMsg(null);
    try {
      const dataUrl = await readFileAsDataUrl(file);
      setCapturedFrames((prev) => ({ ...prev, [angle]: dataUrl }));
      setStatusMsg(`Loaded ${angle.replace("_", " ")} photo for MediaPipe + MHR reconstruction.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to read image file.");
    }
  };

  const handleCancelReconstruction = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    setSubmitting(false);
    setStatusMsg("Reconstruction cancelled.");
  };

  const handleSubmitReconstruction = async () => {
    setErrorMsg(null);
    setStatusMsg(null);
    const frameList = (Object.entries(capturedFrames) as [CaptureAngle, string][])
      .filter(([, b64]) => Boolean(b64))
      .map(([angle, image_b64]) => ({ angle, image_b64 }));

    if (frameList.length === 0) {
      setErrorMsg(
        "Capture at least one guided video frame (or upload Front/Side/Rear photos in Photo Fallback) before running MHR reconstruction."
      );
      return;
    }

    const controller = new AbortController();
    abortRef.current = controller;
    setSubmitting(true);
    setStatusMsg("Running MediaPipe Pose Landmarker & Meta MHR multi-view fitting...");
    try {
      const updated = await commerceApi.reconstructFromVideo(
        {
          height_cm: heightCm,
          frames: frameList,
          confirm_overwrite:
            confirmOverwrite || !bodyModel.provenance?.is_validated,
        },
        controller.signal
      );
      stopCamera();
      onUpdated(updated);
      const q = updated.reconstruction_quality;
      setStatusMsg(
        `MHR reconstruction complete (${q?.valid_views?.length ?? frameList.length} valid view(s), ${q?.fit_time_s ?? "—"}s). Review extracted measurements & confidence before approving.`
      );
    } catch (err) {
      if ((err as Error)?.name === "AbortError") return;
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Reconstruction failed. Please recapture with full-body framing and even lighting."
      );
    } finally {
      abortRef.current = null;
      setSubmitting(false);
    }
  };

  if (!hasConsent) {
    return (
      <div className="rounded-xl border border-stone-200 bg-white p-5">
        <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-stone-500">
          Guided Video Capture · Consent Required
        </p>
        <h3 className="mt-1 font-serif text-lg text-stone-900">
          Enable Private Camera Proportion &amp; Complexion Preview
        </h3>
        <p className="mt-2 text-xs leading-relaxed text-stone-600">
          Video frames are processed solely for MediaPipe pose extraction and
          Meta MHR 3D body fitting under your explicit consent. Raw video is
          never stored or sent to external LLMs.
        </p>
        <button
          type="button"
          data-testid="grant-video-consent-btn"
          onClick={onGrantCameraConsent}
          className="mt-4 rounded-lg bg-stone-900 px-4 py-2 text-xs font-medium text-white hover:bg-stone-800"
        >
          Grant Camera &amp; Measurement Consent
        </button>
      </div>
    );
  }

  const capturedCount = Object.values(capturedFrames).filter(Boolean).length;

  return (
    <div
      data-testid="guided-video-capture-panel"
      className="space-y-4 rounded-xl border border-stone-200 bg-white p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-stone-500">
            MediaPipe + Meta MHR Capture
          </p>
          <h3 className="font-serif text-lg text-stone-900">
            Guided Multi-View Body Reconstruction
          </h3>
        </div>
        <div className="flex rounded-lg border border-stone-200 p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => setCaptureMode("GUIDED_VIDEO")}
            className={`rounded-md px-2.5 py-1 font-medium ${
              captureMode === "GUIDED_VIDEO"
                ? "bg-stone-900 text-white"
                : "text-stone-600"
            }`}
          >
            Guided Video
          </button>
          <button
            type="button"
            onClick={() => setCaptureMode("PHOTO_FALLBACK")}
            className={`rounded-md px-2.5 py-1 font-medium ${
              captureMode === "PHOTO_FALLBACK"
                ? "bg-stone-900 text-white"
                : "text-stone-600"
            }`}
          >
            Photo Fallback
          </button>
        </div>
      </div>

      {/* Height Calibration */}
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-xs">
          <span className="font-medium text-stone-700">Height Calibration (cm)</span>
          <input
            type="number"
            min={120}
            max={230}
            value={heightCm}
            onChange={(e) => setHeightCm(Number(e.target.value) || 178)}
            className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-1.5 text-xs"
          />
        </label>
        <div className="text-xs">
          <span className="font-medium text-stone-700">Capture Status</span>
          <div className="mt-1 flex items-center gap-2 rounded-lg border border-stone-200 bg-stone-50 px-3 py-1.5">
            <span
              className={`inline-block h-2 w-2 rounded-full ${
                capturedCount >= 2 ? "bg-emerald-600" : "bg-amber-600"
              }`}
            />
            <span className="text-[11px] text-stone-700">
              {capturedCount} / 5 angles captured
              {lightingScore !== null ? ` · Light ${Math.round(lightingScore * 100)}%` : ""}
            </span>
          </div>
        </div>
      </div>

      {/* Angle Selector & Status */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        {ALL_ANGLES.map((ang) => {
          const hasFrame = Boolean(capturedFrames[ang.key]);
          const isCurrent = activeAngle === ang.key;
          return (
            <button
              key={ang.key}
              type="button"
              onClick={() => setActiveAngle(ang.key)}
              title={ang.hint}
              className={`rounded-lg border px-2.5 py-2 text-left text-[11px] transition ${
                isCurrent
                  ? "border-stone-900 bg-stone-900 text-white"
                  : hasFrame
                    ? "border-emerald-700 bg-emerald-50 text-emerald-900"
                    : "border-stone-200 bg-stone-50 text-stone-700"
              }`}
            >
              <div className="font-medium">
                {ang.label} {hasFrame ? "✓" : ""}
              </div>
              <div className="mt-0.5 truncate text-[10px] opacity-80">{ang.hint}</div>
            </button>
          );
        })}
      </div>

      {captureMode === "GUIDED_VIDEO" ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            {!cameraActive ? (
              <button
                type="button"
                onClick={startCamera}
                className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-medium text-stone-800 hover:bg-stone-50"
              >
                Open Live Camera Preview
              </button>
            ) : (
              <>
                <button
                  type="button"
                  onClick={captureLiveAngleFrame}
                  className="rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-medium text-white"
                >
                  Capture {activeAngle.replace("_", " ")} Frame
                </button>
                <button
                  type="button"
                  onClick={stopCamera}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-xs text-stone-700"
                >
                  Stop Camera
                </button>
              </>
            )}
          </div>
          <canvas ref={canvasRef} className="hidden" />
          {cameraActive && (
            <div className="overflow-hidden rounded-lg border border-stone-200 bg-black">
              <video ref={videoRef} muted playsInline className="max-h-56 w-full object-cover" />
            </div>
          )}
        </div>
      ) : (
        <div className="grid gap-2 sm:grid-cols-2">
          {ALL_ANGLES.slice(0, 4).map((ang) => (
            <label
              key={ang.key}
              className="flex items-center justify-between rounded-lg border border-stone-200 bg-stone-50 px-3 py-2 text-[11px]"
            >
              <span className="font-medium text-stone-700">{ang.label} Photo</span>
              <input
                type="file"
                accept="image/*"
                data-testid={`upload-angle-${ang.key}`}
                onChange={(e) =>
                  void handlePhotoUpload(ang.key, e.target.files?.[0] ?? null)
                }
                className="max-w-[160px] text-[10px]"
              />
            </label>
          ))}
        </div>
      )}

      {bodyModel.provenance?.is_validated && (
        <label className="flex items-center gap-2 text-xs text-stone-700">
          <input
            type="checkbox"
            checked={confirmOverwrite}
            onChange={(e) => setConfirmOverwrite(e.target.checked)}
          />
          Replace my previously approved measurements with this reconstruction
        </label>
      )}

      {errorMsg && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">
          {errorMsg}
        </p>
      )}
      {statusMsg && (
        <p className="rounded-lg bg-stone-100 px-3 py-2 text-xs text-stone-800">
          {statusMsg}
        </p>
      )}

      <div className="flex gap-2">
        <button
          type="button"
          data-testid="submit-video-capture-btn"
          disabled={submitting || capturedCount === 0}
          onClick={handleSubmitReconstruction}
          className="flex-1 rounded-lg bg-stone-900 px-4 py-2.5 text-xs font-medium text-white hover:bg-stone-800 disabled:opacity-50"
        >
          {submitting
            ? "Fitting Meta MHR Model..."
            : `Reconstruct Body with MediaPipe + MHR (${capturedCount} view${capturedCount === 1 ? "" : "s"})`}
        </button>
        {submitting && (
          <button
            type="button"
            onClick={handleCancelReconstruction}
            className="rounded-lg border border-stone-300 px-3 py-2.5 text-xs text-stone-700"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}
