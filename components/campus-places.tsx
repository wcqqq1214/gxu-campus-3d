import { useMemo, useRef } from 'react';
import { Menu } from '@base-ui/react/menu';
import {
  Building2,
  Check,
  ChevronRight,
  GraduationCap,
  Landmark as Gate,
  ListFilter,
  MapPinned,
  Route,
  Search,
  Trophy,
  Utensils,
  X,
} from 'lucide-react';
import { useCampusLocale } from '@/components/campus-locale';
import { Input } from '@/components/ui/input';
import {
  buildingLocationLabel,
  destinationName,
  getPlaceSearchIndex,
} from '@/lib/campus/navigation';
import type { Building, Category, Landmark } from '@/lib/campus/types';
import { CATEGORY_NAMES } from '@/lib/campus/types';

const BUILDING_RESULT_LIMIT = 40;
const CATEGORY_ORDER: Category[] = [
  'academic',
  'culture',
  'landmark',
  'infrastructure',
  'living',
  'service',
];
const categoryIcons = {
  academic: GraduationCap,
  culture: Trophy,
  landmark: Gate,
  infrastructure: Route,
  living: Utensils,
  service: MapPinned,
};
export type PlaceFilter = 'all' | Category;

/** Search field and place list of the explore tab. */
export function CampusPlaces({
  landmarks,
  buildings,
  query,
  filter,
  onFilterChange,
  selected,
  hovered,
  ready,
  failed,
  onQueryChange,
  onSearchFocus,
  onHover,
  onChoose,
  onRetry,
}: {
  landmarks: Landmark[];
  buildings: Building[];
  query: string;
  filter: PlaceFilter;
  onFilterChange: (filter: PlaceFilter) => void;
  selected: string | null;
  hovered: string | null;
  ready: boolean;
  failed: boolean;
  onQueryChange: (query: string) => void;
  onSearchFocus: () => void;
  onHover: (id: string | null) => void;
  onChoose: (id: string) => void;
  onRetry: () => void;
}) {
  const { t, locale } = useCampusLocale();
  const searchWrap = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const index = useMemo(
    () => getPlaceSearchIndex(buildings, landmarks),
    [buildings, landmarks],
  );
  const {
    places: landmarkMatches,
    buildings: matches,
    buildingsFirst,
  } = useMemo(() => index.query(query, locale), [index, query, locale]);
  const searching = Boolean(query.trim());
  const include = (p: Landmark | Building) =>
    filter === 'all' || p.category === filter;
  const places = (searching ? landmarkMatches : index.stops).filter(include);
  const buildingMatches = matches.filter(include);
  const resultCount = places.length + buildingMatches.length;
  const outsideFilter =
    searching && !resultCount && landmarkMatches.length + matches.length > 0;
  const groups = searching
    ? places.length
      ? [{ key: 'search', name: t('精选地点'), places }]
      : []
    : CATEGORY_ORDER.map((key) => ({
        key,
        name: t(CATEGORY_NAMES[key]),
        places: places.filter((p) => p.category === key),
      })).filter((group) => group.places.length);
  function resetSearch() {
    onQueryChange('');
    searchWrap.current?.querySelector('input')?.focus();
  }
  function resetFilter() {
    onFilterChange('all');
    searchWrap.current?.querySelector('input')?.focus();
  }
  const landmarkRows = (
    <PlaceGroups
      key="places"
      query={query}
      groups={groups}
      selected={selected}
      hovered={hovered}
      ready={ready}
      searching={searching && !buildingMatches.length}
      onHover={onHover}
      onChoose={onChoose}
    />
  );
  const buildingRows = (
    <BuildingResults
      key="buildings"
      buildings={buildingMatches}
      landmarks={landmarks}
      selected={selected}
      ready={ready}
      titled={places.length > 0}
      onChoose={onChoose}
    />
  );
  return (
    <>
      <div className="place-finder" ref={searchWrap}>
        <div className="search-wrap">
          <Search size={16} />
          <Input
            type="search"
            onFocus={onSearchFocus}
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.nativeEvent.isComposing ||
                e.altKey ||
                e.ctrlKey ||
                e.metaKey ||
                !ready
              )
                return;
              if (e.key === 'Escape') {
                e.preventDefault();
                if (query) resetSearch();
                else if (filter !== 'all') resetFilter();
              }
              if (e.key === 'ArrowDown' || (e.key === 'Enter' && searching)) {
                const first =
                  list.current?.querySelector<HTMLButtonElement>('.place-row');
                if (!first) return;
                e.preventDefault();
                if (e.key === 'Enter') first.click();
                else first.focus();
              }
            }}
            enterKeyHint="search"
            placeholder={t('搜索地点或建筑')}
            aria-label={t('搜索校园地点')}
          />
          {query && (
            <button title={t('清除搜索')} onClick={resetSearch}>
              <X size={14} />
            </button>
          )}
        </div>
        <Menu.Root>
          <Menu.Trigger
            className="place-filter"
            data-filtered={filter !== 'all'}
            aria-label={t('筛选地点')}
            title={filter === 'all' ? t('筛选地点') : t(CATEGORY_NAMES[filter])}
          >
            <ListFilter size={18} aria-hidden="true" />
          </Menu.Trigger>
          <Menu.Portal>
            <Menu.Positioner
              className="language-menu-positioner"
              side="bottom"
              align="end"
              sideOffset={6}
            >
              <Menu.Popup
                className="language-menu place-filter-menu"
                aria-label={t('筛选地点')}
              >
                <Menu.RadioGroup value={filter} onValueChange={onFilterChange}>
                  {(['all', ...CATEGORY_ORDER] as const).map((key) => (
                    <Menu.RadioItem
                      className="language-menu-item"
                      key={key}
                      value={key}
                      closeOnClick
                    >
                      {key === 'all' ? t('全部地点') : t(CATEGORY_NAMES[key])}
                      <Menu.RadioItemIndicator>
                        <Check size={16} aria-hidden="true" />
                      </Menu.RadioItemIndicator>
                    </Menu.RadioItem>
                  ))}
                </Menu.RadioGroup>
              </Menu.Popup>
            </Menu.Positioner>
          </Menu.Portal>
        </Menu.Root>
      </div>
      {filter !== 'all' && (
        <button className="filter-reset" onClick={resetFilter}>
          {t(CATEGORY_NAMES[filter])}
          <X size={14} aria-hidden="true" />
          <span className="sr-only">{t('清除筛选')}</span>
        </button>
      )}
      <output
        className="result-heading"
        data-searching={searching}
        aria-atomic="true"
      >
        {searching
          ? t('{count} 个结果', { count: resultCount })
          : t('{count} 个地点', { count: resultCount })}
      </output>
      <div className="places" ref={list}>
        {!landmarks.length ? (
          failed ? (
            <div className="empty-state">
              <p>{t('地点数据加载失败')}</p>
              <button className="search-reset" onClick={onRetry}>
                {t('重新加载')}
              </button>
            </div>
          ) : (
            <output className="empty-state">{t('正在加载地点…')}</output>
          )
        ) : resultCount ? (
          <>
            {buildingsFirst
              ? [buildingRows, landmarkRows]
              : [landmarkRows, buildingRows]}
          </>
        ) : (
          <div className="empty-state">
            <p>
              {outsideFilter
                ? t('当前分类没有匹配结果')
                : t('没有找到相关地点或建筑')}
            </p>
            <button
              className="search-reset"
              onClick={outsideFilter ? resetFilter : resetSearch}
            >
              {outsideFilter ? t('在全部地点中搜索') : t('清空搜索')}
            </button>
          </div>
        )}
      </div>
    </>
  );
}

function PlaceGroups({
  query,
  groups,
  selected,
  hovered,
  ready,
  searching,
  onHover,
  onChoose,
}: {
  query: string;
  groups: { key: string; name: string; places: (Landmark | Building)[] }[];
  selected: string | null;
  hovered: string | null;
  ready: boolean;
  searching: boolean;
  onHover: (id: string | null) => void;
  onChoose: (id: string) => void;
}) {
  const { locale } = useCampusLocale();
  return (
    <>
      {groups.map((group) => (
        <section
          className="place-group"
          key={group.key}
          aria-label={group.name}
        >
          {!searching && <GroupHeading group={group} />}
          {group.places.map((p) => (
            <button
              key={p.id}
              data-place-id={p.id}
              aria-current={selected === p.id ? 'location' : undefined}
              className={`place-row ${selected === p.id ? 'selected' : ''} ${hovered === p.id ? 'linked-hover' : ''}`}
              onPointerEnter={() => onHover(p.id)}
              onPointerLeave={() => onHover(null)}
              onFocus={() => onHover(p.id)}
              onBlur={() => onHover(null)}
              onClick={() => onChoose(p.id)}
              disabled={!ready}
            >
              <span className="place-copy">
                <strong>{destinationName(p, locale, query)}</strong>
              </span>
              <ChevronRight size={16} aria-hidden="true" />
            </button>
          ))}
        </section>
      ))}
    </>
  );
}

function GroupHeading({
  group,
}: {
  group: { key: string; name: string; places: (Landmark | Building)[] };
}) {
  const Icon =
    group.key === 'search'
      ? MapPinned
      : categoryIcons[group.places[0].category];
  return (
    <h3>
      <Icon size={15} aria-hidden="true" />
      {group.name}
      <span aria-hidden="true">{group.places.length}</span>
    </h3>
  );
}

function BuildingResults({
  buildings,
  landmarks,
  selected,
  ready,
  titled,
  onChoose,
}: {
  buildings: Building[];
  landmarks: Landmark[];
  selected: string | null;
  ready: boolean;
  titled: boolean;
  onChoose: (id: string) => void;
}) {
  const { t, locale } = useCampusLocale();
  if (!buildings.length) return null;
  const shown = buildings.slice(0, BUILDING_RESULT_LIMIT);
  return (
    <section
      className="place-group building-results"
      aria-label={t('其他建筑')}
    >
      {titled && <h3>{t('其他建筑')}</h3>}
      {shown.map((b) => (
        <button
          key={b.id}
          data-place-id={b.id}
          className={`place-row building-row ${selected === b.id ? 'selected' : ''}`}
          onClick={() => onChoose(b.id)}
          disabled={!ready}
        >
          <Building2 size={15} className="place-kind" aria-hidden="true" />
          <span className="place-copy">
            <strong>{destinationName(b, locale)}</strong>
            <small>
              <span>{t(CATEGORY_NAMES[b.category])}</span>
              <span>{buildingLocationLabel(b, landmarks, locale)}</span>
            </small>
          </span>
          <ChevronRight size={16} aria-hidden="true" />
        </button>
      ))}
      {buildings.length > shown.length && (
        <p className="result-more">
          {t('还有 {count} 处，请输入更完整的名称', {
            count: buildings.length - shown.length,
          })}
        </p>
      )}
    </section>
  );
}
