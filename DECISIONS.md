# DECISIONS — Ridgeline Weather Network

## 1. The technician visit

I would send the technician to S07 (Riverbend Farm). The wind readings dropped sharply after a different-brand anemometer was fitted on 26 March. In my five-day comparison, S07's average wind-speed ratio to S03 fell from 1.248 to 0.277(around 78% lower). That doesn't prove the sensor is faulty, but the timing and the size of the change make it my first priority.

With only one hour, I would first check the logger's pulse-to-wind-speed setting against the new anemometer's specifications. Next, I would inspect its wiring, mounting and freely rotating cups, then compare live readings with a handheld meter if available. I would record the settings and findings before leaving. S02 is my second choice, because its new pressure board may be miscalibrated. I picked S07 because the fault may still be affecting every day's wind data and could be checked or fixed during one short visit. S02 would need a reliable pressure reference to confirm its offset.

## 2. My least certain flag

The flag I am least sure about is S02's pressure data after 21 March. Its pressure board was replaced without calibration, and the median S02–S03 pressure difference changed from about −10.0 to −3.3 hPa. That suggests a calibration shift. But pressure also changes with weather, the stations have different elevations, and there was no obvious jump at the approximate replacement time. I marked the affected pressure data `exclude` for now, rather than guessing a correction. One simultaneous measurement using a calibrated pressure meter at S02 would help resolve this.

## 3. Where AI was wrong

One AI-assisted script reported “Repeated ghi_wm2: 42 runs >= 6 hours” across several stations. That initially looked like a widespread frozen-sensor problem. On checking the readings, I realised the repeated zero sunlight values followed the normal day–night cycle, so they should not become fault flags.

Another early interpretation of S08 was that its 70 fewer rows simply meant 70 missing readings. I checked the timestamps and found 214 missing intervals plus 144 duplicated timestamps. The row count alone hid both problems. That taught me to inspect the actual records instead of relying only on summary counts.

## 4. If this ran on 500 stations

I would schedule the checker daily, keep a history of problems, and group repeated flags into incidents so the coordinator only sees important alerts. I'd use each station's normal patterns and nearby stations as references instead of depending on one fixed threshold everywhere. I would drop alerts for expected behaviour, like zero sunlight at night, and stop manually reviewing every minor flag. I would not automate uncertain calibration fixes or delete unusual but plausible weather readings without stronger evidence or human review.

## 5. Solar noon at S04 — by hand

S04's longitude is 105.146° W (or −105.146°). Earth rotates about 15° per hour.

- Longitude difference: 105.146 ÷ 15 ≈ 7.01 hours ≈ 7 hours 1 minute.
- Since S04 is west of Greenwich: 12:00 + 7:01 = 19:01 UTC.
- Around 20 March, the equation of time is approximately −7 minutes, making solar noon about 19:08 UTC.

This gives a rough reference for checking whether the sunlight readings and logger timestamps are aligned. The highest measured sunlight will not always happen at solar noon because clouds can interfere.
