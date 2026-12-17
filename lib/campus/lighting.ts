import type { Preset } from './types';

/** Artistic daylight studies, not a solar-position or measured illuminance model. */
export const LIGHTING: Record<
  Preset,
  {
    sun: string;
    power: number;
    hemisphere: number;
    skyLight: string;
    bounce: string;
    fill: string;
    fillPower: number;
    environment: number;
    exposure: number;
    direction: [number, number, number];
  }
> = {
  morning: {
    sun: '#e9f2ff',
    power: 3.0,
    hemisphere: 0.78,
    skyLight: '#ccdef5',
    bounce: '#79836c',
    fill: '#b6d0ed',
    fillPower: 0.2,
    environment: 0.25,
    exposure: 1.0,
    direction: [-1300, 620, 700],
  },
  // Lift the covered walkways with sky and bounce light while keeping
  // the same sun direction and preserving detail on pale roof planes.
  day: {
    sun: '#fff2dc',
    power: 2.34,
    hemisphere: 1.4,
    skyLight: '#dfedf9',
    bounce: '#9a9684',
    fill: '#d0e1eb',
    fillPower: 0.22,
    environment: 0.27,
    exposure: 0.94,
    direction: [-700, 1400, 600],
  },
  evening: {
    sun: '#ffd0a0',
    power: 3.65,
    hemisphere: 0.6,
    skyLight: '#d9ddec',
    bounce: '#85715f',
    fill: '#b5c7e3',
    fillPower: 0.12,
    environment: 0.19,
    exposure: 0.98,
    direction: [1450, 270, 650],
  },
  night: {
    sun: '#aac8ed',
    power: 0.78,
    hemisphere: 0.44,
    skyLight: '#8ca7ce',
    bounce: '#445264',
    fill: '#779ec8',
    fillPower: 0.095,
    environment: 0.17,
    exposure: 1.02,
    direction: [-700, 1000, -600],
  },
};
