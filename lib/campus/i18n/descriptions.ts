/** Visitor descriptions, keyed by stable landmark ID rather than translated names. */
export const englishDescriptions: Record<string, string> = {
  'quanxue-island':
    'Yueya Lake wraps around three sides of this east campus peninsula. The wings of Zhixing Academy enclose a courtyard.',
  'north-campus-north-gate':
    'On the north side of Xiuxiang Avenue, the former Xingjian East Gate leads into the North Campus teaching area. Globe lamps top the gateposts, with a single-storey guardhouse on the east side.',
  'east-campus-north-gate':
    'On the south side of Xiuxiang Avenue, just east of Student Residence Hall East 29, a pair of beige capped piers frames two metal gate leaves.',
  'north-public-gate':
    'Two stone pillars mark the Nongyuan Road entrance north of the West Campus tennis centre. Just inside, vehicles pass on either side of a guard booth on the central island.',
  'donggao-gate':
    'A low pavilion with a rectangular sign above its street-facing eave marks this entrance on Xiuling Road.',
  'veterinary-hospital':
    'The teaching animal hospital on northern Luban Road occupies a long north–south building. Broad steps lead to a glazed entrance beneath a canopy bearing red lettering.',
  'south-gate':
    'A three-bay stone gateway on Daxue East Road, with a taller central bay and the university’s red Chinese name facing south.',
  'south-side-gate':
    'A functional entrance beside the Xueyuan Building on Daxue East Road, with divided vehicle lanes, a central checkpoint and pedestrian passages toward the light industry precinct.',
  library:
    'Side wings link the north and south buildings around an open-air courtyard. Blue-green glazing and pale walls sit beneath open white roof frames.',
  huixue:
    'A campus hall for performances and cultural events, with dark pitched roofs and colonnades in the university’s traditional style.',
  auditorium:
    'A historic campus building with classical columns and a triangular pediment framing its entrance.',
  stadium:
    'The comprehensive gymnasium on the west campus, defined by a broad shallow-pitched roof, vertical piers and a glazed entrance.',
  'student-center':
    'A student activity space beside Biyun Lake, with flowing floor plates and continuous windows reflected in the water. A spiral stair leads to the Old Water Tower Café at the west end of the second floor. Window seats look onto the brick tower.',
  'teaching-six':
    'A large teaching complex on the east campus, built around three enclosed courtyards linked by corridors with entrances on all four sides.',
  'teaching-two':
    'Nanning Building stands on the west campus. Pink galleries meet the classroom windows on its south face. Its name runs vertically down the pale west end wall.',
  laboratory:
    'A large laboratory building along the southern campus axis behind the South Gate, with a stepped front facade.',
  computer:
    'A compact high-rise teaching and research building on the west campus, with a vertical glass core and pink side walls.',
  'international-residence':
    'A high-rise residence southeast of Biyun Lake, connected to the podium of the former International College building.',
  'new-east-gate':
    'The Xindongyuan entrance on Xiuling Road West Lane 1, with silver fins, a gold university name and an east-side pedestrian entrance beside Student Residence Hall East 25.',
  'east-gate':
    'A stone gateway on Xiuling Road. A broad, shallow arch spans the roadway, with a smaller, nearly semicircular arch over each side walkway.',
  'west-gate':
    'A curved beige gatehouse and a university name wall with a sloping edge mark the tree-lined entrance on Luban Road.',
  'chongzuo-bridge':
    'An underpass connecting campus areas on either side of Nongyuan Road. Raised walkways meet ramps, with rounded railings along the road.',
  'bocui-bridge':
    'A campus connection along Nongyuan Road, carrying internal traffic beneath the public road.',
  'huixian-bridge':
    'An underpass connecting campus areas across Nongyuan Road, with the public street above and campus paths below.',
  'time-gate':
    'The Zhou Brothers’ stainless steel sculpture stands about 12.8 m tall on the square north of the library. Its three supports represent the past, present and future.',
  'teaching-ten':
    'Known as Shijiao, this building north of the square by the east campus library connects a curved low-rise teaching section to a taller northern wing, with smart classrooms and lecture halls.',
  huicui:
    'A campus guest hotel occupying the north wing of the building shared with the School of Journalism and Communication on the west campus, fronted by tall columns and a canopy. Huicui Dining Hall is on the seventh floor via the north lobby elevators.',
};

export function landmarkDescription(
  place: { id: string; description: string },
  locale: 'zh' | 'en',
) {
  if (locale === 'en')
    return englishDescriptions[place.id] ?? place.description;
  // Preserve source data while making the historical institution status clear to visitors.
  return place.id === 'international-residence'
    ? place.description.replace('国际学院裙楼', '原国际学院裙楼')
    : place.description;
}
