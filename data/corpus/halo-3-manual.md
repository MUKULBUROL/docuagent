# Thornbury Halo 3 Weather Station: Field Manual

Thornbury Instruments builds the Halo 3 for farm, vineyard and small-airport
weather recording. This manual covers installation, the reporting cycle and
routine maintenance. It describes the fictional Halo 3 only; Thornbury
Instruments is a made-up company used as a sample corpus.

## What the station measures

The Halo 3 records wind speed and direction, air temperature, relative
humidity, barometric pressure and rainfall. Readings are written to internal
memory and pushed to a gateway over a 2.4 GHz radio link.

## Measurement range

- Wind speed: 0 to 60 m/s, with a resolution of 0.1 m/s.
- Air temperature: -30 to +60 degrees Celsius, with a resolution of 0.1 degree.
- Relative humidity: 0 to 100 percent, with a resolution of 0.5 percent.
- Rainfall: 0.2 mm per tip of the rain gauge bucket.

Wind speed above 60 m/s is outside the sensor's range. The station logs the
event as "over-range" rather than inventing a number.

## Power and reporting cycle

The internal battery lasts about 180 days at the default reporting interval of
15 minutes. Shortening the interval to 5 minutes roughly halves battery life.
The station reports its battery percentage with every upload.

## Maintenance

- Clean the rain gauge funnel and bucket every 30 days. Debris in the funnel is
  the most common cause of under-reported rainfall.
- Wipe the wind cups with a damp cloth every 90 days.
- Replace the battery when the reported percentage falls below 15 percent.
- Check the mounting bolts after any storm with gusts above 25 m/s.

## Mounting

Mount the station on a pole at least 2 m above the ground and at least 10 m from
buildings or trees. A clear fetch matters more than height: a station in the
shelter of a wall reads low wind all year.
