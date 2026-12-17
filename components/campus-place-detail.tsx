import { Share2 } from 'lucide-react';
import { useCampusLocale } from '@/components/campus-locale';
import { CampusViewControls } from '@/components/campus-view-controls';
import { landmarkDescription } from '@/lib/campus/i18n/descriptions';
import {
  buildingLocationLabel,
  isFeaturedBuilding,
} from '@/lib/campus/navigation';
import type { Building, Landmark, LandmarkView } from '@/lib/campus/types';
import { CATEGORY_NAMES } from '@/lib/campus/types';

function BuildingFacts({ building }: { building: Building }) {
  const { t } = useCampusLocale();
  const height = Math.round(building.height);
  if (building.id === 'way/759132933')
    return t('东段 7 层，西段 6 层，最高约 {height} 米', { height });
  if (building.levels != null && building.levels >= 1)
    return t('约 {levels} 层，高约 {height} 米', {
      levels: Math.round(building.levels),
      height,
    });
  return t('高约 {height} 米', { height });
}

/** Detail of the selected landmark or, failing that, ordinary building. */
export function CampusPlaceDetail({
  title,
  landmark,
  building,
  landmarks,
  view,
  orbit,
  reducedMotion,
  onViewChange,
  onOrbitChange,
  onShare,
}: {
  title: string;
  landmark?: Landmark;
  building?: Building;
  landmarks: Landmark[];
  view: LandmarkView | null;
  orbit: boolean;
  reducedMotion: boolean;
  onViewChange: (view: LandmarkView) => void;
  onOrbitChange: () => void;
  onShare: () => void;
}) {
  const { t, locale } = useCampusLocale();
  const current = (landmark ?? building)!;
  return (
    <section className="place-detail" aria-label={t('地点详情')}>
      <div className="detail-heading">
        <h2>{title}</h2>
        <p className="detail-meta">
          <span className="detail-category">
            {t(CATEGORY_NAMES[current.category])}
          </span>
          {!landmark && (
            <span className="building-location">
              {buildingLocationLabel(building!, landmarks, locale)}
            </span>
          )}
        </p>
      </div>
      {landmark ? (
        <p>{landmarkDescription(landmark, locale)}</p>
      ) : (
        <p className="building-facts">
          <BuildingFacts building={building!} />
        </p>
      )}
      {building?.id === 'way/759609659' && (
        <p>{t('风味餐厅入口在碧湖苑主楼东侧。')}</p>
      )}
      <CampusViewControls
        landmark={landmark}
        featuredBuilding={
          building && isFeaturedBuilding(building.id) ? building : undefined
        }
        view={view}
        orbit={orbit}
        reducedMotion={reducedMotion}
        onViewChange={onViewChange}
        onOrbitChange={onOrbitChange}
      />
      <div className="detail-actions">
        <button onClick={onShare}>
          <Share2 size={14} />
          {t('分享视角')}
        </button>
      </div>
    </section>
  );
}
