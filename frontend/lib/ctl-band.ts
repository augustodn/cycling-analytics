type CtlDay = { date: string; ctl?: number };

export function ctlHealthyBand(days: CtlDay[]) {
  const byDate = new Map(days.map((day) => [day.date, day.ctl]));
  return days.map((day) => {
    const previousSunday = new Date(`${day.date}T00:00:00Z`);
    previousSunday.setUTCDate(previousSunday.getUTCDate() - (previousSunday.getUTCDay() || 7));
    const ctl = byDate.get(previousSunday.toISOString().slice(0, 10));
    return typeof ctl === "number" && Number.isFinite(ctl)
      ? { lower: ctl + 5, upper: ctl + 8 }
      : { lower: null, upper: null };
  });
}
