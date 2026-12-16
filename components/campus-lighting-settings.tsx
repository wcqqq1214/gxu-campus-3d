import { useState } from 'react';
import { Check, Moon, Sun, Sunrise, Sunset } from 'lucide-react';
import { useCampusLocale } from '@/components/campus-locale';
import { asset } from '@/lib/campus/boot';
import type { MessageKey } from '@/lib/campus/i18n';
import type { Preset, Quality } from '@/lib/campus/types';
import { lightingSlots, previewKey } from '@/lib/campus/viewpoints';

const PRESETS: [Preset, MessageKey, typeof Sun][] = [
  ['morning', '清晨', Sunrise],
  ['day', '白天', Sun],
  ['evening', '黄昏', Sunset],
  ['night', '夜晚', Moon],
];
const QUALITY_OPTIONS: [Quality, MessageKey][] = [
  ['auto', '自动'],
  ['fine', '精细'],
  ['smooth', '流畅'],
];

/** Time-of-day presets and rendering quality. */
export function CampusLightingSettings({
  viewpoint,
  preset,
  quality,
  onPresetChange,
  onQualityChange,
}: {
  viewpoint: string | null;
  preset: Preset;
  quality: Quality;
  onPresetChange: (preset: Preset) => void;
  onQualityChange: (quality: Quality) => void;
}) {
  const { t } = useCampusLocale();
  const [missing, setMissing] = useState<string | null>(null);
  const key = previewKey(viewpoint);
  const preview = key === missing ? null : asset(`images/views/${key}.webp`);
  return (
    <>
      <div className="preset-grid">
        {PRESETS.map(([p, label, Icon]) => (
          <button
            key={p}
            className={preset === p ? 'active' : ''}
            onClick={() => onPresetChange(p)}
            aria-pressed={preset === p}
            aria-label={t(label)}
          >
            <span className="preset-preview">
              {preview ? (
                <img
                  src={preview}
                  className="preset-sheet"
                  data-slot={lightingSlots.indexOf(p)}
                  width={768}
                  height={432}
                  alt=""
                  onError={() => setMissing(key)}
                />
              ) : (
                <img
                  src={asset(`images/presets/${p}.jpg`)}
                  width={640}
                  height={360}
                  alt=""
                />
              )}
            </span>
            <span className="preset-caption">
              <Icon size={16} />
              {t(label)}
              {preset === p && <Check size={14} />}
            </span>
          </button>
        ))}
      </div>
      <div className="setting-row">
        <span id="quality-title">{t('画质')}</span>
        <fieldset className="segmented" aria-labelledby="quality-title">
          {QUALITY_OPTIONS.map(([q, label]) => (
            <button
              key={q}
              aria-pressed={quality === q}
              onClick={() => onQualityChange(q)}
            >
              {t(label)}
            </button>
          ))}
        </fieldset>
      </div>
    </>
  );
}
