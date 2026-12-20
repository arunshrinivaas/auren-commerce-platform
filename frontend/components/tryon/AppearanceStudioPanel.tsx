"use client";

import { useState } from "react";
import { commerceApi } from "@/lib/api-client";
import type { AppearanceProfile } from "@/types/commerce";

const COMPLEXION_SWATCHES: { label: string; hex: string }[] = [
  { label: "Fair Cool", hex: "#ebd0be" },
  { label: "Fair Neutral", hex: "#e2bfa7" },
  { label: "Light Warm", hex: "#d4ab8b" },
  { label: "Warm Medium", hex: "#c89673" },
  { label: "Olive Medium", hex: "#b88764" },
  { label: "Warm Tan", hex: "#a7714e" },
  { label: "Rich Umber", hex: "#855437" },
  { label: "Deep Espresso", hex: "#5a3724" },
];

const HAIR_STYLES: { value: AppearanceProfile["hair_style"]; label: string }[] = [
  { value: "SHORT_TAPER", label: "Short Taper" },
  { value: "TEXTURED_CROP", label: "Textured Crop" },
  { value: "SIDE_PART", label: "Side Part" },
  { value: "BUZZ", label: "Buzz" },
  { value: "LONG_SWEPT", label: "Long Swept" },
];

const HAIR_COLORS: { label: string; hex: string }[] = [
  { label: "Jet Black", hex: "#1b1817" },
  { label: "Dark Espresso", hex: "#2c221e" },
  { label: "Chestnut", hex: "#563827" },
  { label: "Warm Blonde", hex: "#9c7c54" },
  { label: "Silver Grey", hex: "#8c8b89" },
];

interface AppearanceStudioPanelProps {
  appearance: AppearanceProfile;
  onUpdated: (next: AppearanceProfile) => void;
}

export function AppearanceStudioPanel({
  appearance,
  onUpdated,
}: AppearanceStudioPanelProps) {
  const [complexionHex, setComplexionHex] = useState(appearance.complexion_hex);
  const [complexionLabel, setComplexionLabel] = useState(
    appearance.complexion_label
  );
  const [hairStyle, setHairStyle] = useState<AppearanceProfile["hair_style"]>(
    appearance.hair_style
  );
  const [hairHex, setHairHex] = useState(appearance.hair_hex);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const handleSave = async (confirm: boolean) => {
    setSaving(true);
    setMsg(null);
    try {
      const updated = await commerceApi.updateTryOnAppearance({
        complexion_hex: complexionHex,
        complexion_label: complexionLabel,
        hair_style: hairStyle,
        hair_hex: hairHex,
        confirm,
      });
      onUpdated(updated);
      setMsg(
        confirm
          ? "Digital Human appearance confirmed and saved to your profile."
          : "Appearance preview updated."
      );
    } catch (err) {
      setMsg(
        err instanceof Error ? err.message : "Unable to update appearance."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      data-testid="appearance-studio-panel"
      className="space-y-4 rounded-xl border border-stone-200 bg-white p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-stone-500">
            Appearance &amp; Complexion Studio
          </p>
          <h3 className="font-serif text-lg text-stone-900">
            Tone &amp; Hair Styling
          </h3>
        </div>
        <span
          className={`rounded-full px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-wider ${
            appearance.is_confirmed
              ? "bg-emerald-50 text-emerald-800"
              : "bg-amber-50 text-amber-800"
          }`}
        >
          {appearance.is_confirmed
            ? "Customer Confirmed"
            : appearance.source === "CAMERA_ESTIMATED"
              ? "Camera Estimate · Review"
              : "Studio Default"}
        </span>
      </div>

      {/* Complexion Swatches */}
      <div>
        <p className="mb-2 text-xs font-medium text-stone-700">
          Complexion ({complexionLabel})
        </p>
        <div className="flex flex-wrap gap-2">
          {COMPLEXION_SWATCHES.map((sw) => {
            const selected =
              complexionHex.toLowerCase() === sw.hex.toLowerCase();
            return (
              <button
                key={sw.hex}
                type="button"
                title={sw.label}
                aria-label={sw.label}
                onClick={() => {
                  setComplexionHex(sw.hex);
                  setComplexionLabel(sw.label);
                }}
                className={`h-8 w-8 rounded-full border-2 transition ${
                  selected
                    ? "scale-110 border-stone-900 ring-2 ring-stone-300"
                    : "border-stone-200"
                }`}
                style={{ backgroundColor: sw.hex }}
              />
            );
          })}
        </div>
      </div>

      {/* Hair Style & Colour */}
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-xs">
          <span className="font-medium text-stone-700">Hair Silhouette</span>
          <select
            value={hairStyle}
            onChange={(e) =>
              setHairStyle(e.target.value as AppearanceProfile["hair_style"])
            }
            className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
          >
            {HAIR_STYLES.map((hs) => (
              <option key={hs.value} value={hs.value}>
                {hs.label}
              </option>
            ))}
          </select>
        </label>

        <div>
          <span className="block text-xs font-medium text-stone-700">
            Hair Tone
          </span>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {HAIR_COLORS.map((hc) => (
              <button
                key={hc.hex}
                type="button"
                title={hc.label}
                aria-label={hc.label}
                onClick={() => setHairHex(hc.hex)}
                className={`h-7 w-7 rounded-full border-2 ${
                  hairHex.toLowerCase() === hc.hex.toLowerCase()
                    ? "border-stone-900 ring-2 ring-stone-300"
                    : "border-stone-200"
                }`}
                style={{ backgroundColor: hc.hex }}
              />
            ))}
          </div>
        </div>
      </div>

      {msg && (
        <p className="rounded-lg bg-stone-100 px-3 py-2 text-xs text-stone-800">
          {msg}
        </p>
      )}

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          data-testid="confirm-appearance-btn"
          disabled={saving}
          onClick={() => handleSave(true)}
          className="flex-1 rounded-lg bg-stone-900 px-4 py-2 text-xs font-medium text-white hover:bg-stone-800 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Confirm Appearance"}
        </button>
      </div>
    </div>
  );
}
