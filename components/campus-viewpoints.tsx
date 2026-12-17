import {
  Camera,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import { useCampusLocale } from '@/components/campus-locale';
import { viewpointTitle } from '@/lib/campus/i18n/viewpoints';
import {
  adjacentViewpoint,
  viewpoints,
  type Viewpoint,
} from '@/lib/campus/viewpoints';

export function CampusViewpoints({
  active,
  ready,
  onChange,
}: {
  active: string | null;
  ready: boolean;
  onChange: (view: Viewpoint | null) => void;
}) {
  const { t, locale } = useCampusLocale();
  const current = viewpoints.find((view) => view.id === active);
  const placeholder = t('校园取景') + ' (' + viewpoints.length + ')';
  const caption = current ? viewpointTitle(current, locale) : placeholder;
  const sections = [
    ['south', t('西校园')],
    ['library', t('东校园')],
    ['north', t('北校园')],
    ['morning', t('晨昏与夜景')],
  ].map(([id, label]) => ({
    label,
    index: viewpoints.findIndex((v) => v.id === id),
  }));
  function option(view: Viewpoint) {
    return (
      <option key={view.id} value={view.id}>
        {viewpointTitle(view, locale)}
      </option>
    );
  }
  return (
    <fieldset className="viewpoints" aria-label={t('校园取景')}>
      <label className="viewpoint-picker">
        {!current && <Camera size={16} aria-hidden="true" />}
        <span aria-hidden="true">{caption}</span>
        <select
          aria-label={t('校园取景')}
          title={caption}
          disabled={!ready}
          value={active ?? ''}
          onChange={(event) =>
            onChange(
              viewpoints.find((v) => v.id === event.target.value) ?? null,
            )
          }
        >
          <option value="">{active ? t('退出取景') : placeholder}</option>
          {viewpoints.slice(0, sections[0].index).map(option)}
          {sections.map(({ label, index }, i) => (
            <optgroup key={label} label={label}>
              {viewpoints.slice(index, sections[i + 1]?.index).map(option)}
            </optgroup>
          ))}
        </select>
        <ChevronDown size={15} aria-hidden="true" />
      </label>
      <button
        disabled={!ready}
        aria-label={t('上一机位')}
        title={t('上一机位')}
        onClick={() => onChange(adjacentViewpoint(active, -1))}
      >
        <ChevronLeft size={17} />
      </button>
      <button
        disabled={!ready}
        aria-label={t('下一机位')}
        title={t('下一机位')}
        onClick={() => onChange(adjacentViewpoint(active, 1))}
      >
        <ChevronRight size={17} />
      </button>
      {active && (
        <button
          aria-label={t('退出取景')}
          title={t('退出取景')}
          onClick={() => onChange(null)}
        >
          <X size={16} />
        </button>
      )}
    </fieldset>
  );
}
