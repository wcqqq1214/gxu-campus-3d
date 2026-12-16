import { type Locale, placeName } from './index.ts';

// Descriptive camera captions only. Official place names use the campus gazetteer.
const captions: Record<string, string> = {
  campus: 'Campus panorama',
  research: 'Chongwen Road research area',
  engineering: 'Engineering complex',
  computing: 'Computer Science north lobby',
  island: 'Parking island by Teaching Building 2',
  'west-dorm': 'West Campus residences',
  avenue: 'East Campus tree-lined avenue',
  housing: 'East Campus residences',
  bikes: 'Outside Dongyuan Canteen',
  'east-rows': 'Dongyuan residence rooftops',
  'east-walk': 'Between East Halls 8 and 9',
  'east-room': 'East Hall 8 balconies',
  clinic: 'Campus hospital and surroundings',
  'clinic-side': 'Southeast corner of the hospital',
  graduate: 'Graduate housing under construction',
  courts: 'East Campus courts',
  pitch: 'East Campus football pitch',
  'east-high': 'Donggao residential area',
  agriculture: 'Agricultural research center',
  lecture: 'Circular lecture hall',
  terrace: 'Agricultural research terraces',
  plots: 'East Campus field trials and classrooms',
  north: 'North Campus',
  sixteen: 'No. 16 Teaching Building',
  'north-sport': 'North Campus sports ground',
  morning: 'Morning on Chongwen Road',
  dusk: 'Sunset on Junwu Road',
  evening: 'East Gate at dusk',
  lamps: 'Streetlights on Chongwen Road',
  windows: 'East Campus windows at night',
  'agriculture-night': 'Research center at night',
  'gate-night': 'South Gate at night',
  night: 'Classroom buildings at night',
};

export function viewpointTitle(
  view: { id: string; title: string },
  locale: Locale,
) {
  if (locale === 'en' && captions[view.id]) return captions[view.id];
  return placeName(view.title, locale);
}
