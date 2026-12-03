# Aeron Weather Network — Data Quality Checker

**Name:** Anurag Paul Choudhury  
**Email:** anuragpaul10t@gmail.com 
**Video:** https://drive.google.com/file/d/15D6e7AOfS1nCv15WrrnMblSM6wKwQhTH/view?usp=sharing  
**Run:** `python checker.py <data_pack_folder>`

## Project Overview

This project checks weather data collected from eight community weather stations over six weeks. The aim is to identify unreliable measurements, detect sensor problems, and help the network coordinator decide which data can be used for the climate report.

## Features

- Detects missing and duplicate timestamps.
- Identifies invalid sensor readings.
- Detects frozen sensor values.
- Checks GPS clock errors and recommends corrections when supported by evidence.
- Investigates possible pressure, rainfall, and wind sensor issues using comparisons between stations.

## How to Run

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the checker:

```bash
python checker.py /path/to/data_pack
```

The program generates `flags.csv` in the current working directory.

## Output

The generated `flags.csv` contains the station, affected measurement, start and end times, detected issue, recommended action, and supporting evidence.

Actions are `exclude`, `correct`, or `keep`.

## Limitations

The checker can identify suspicious patterns, but it cannot confirm every hardware fault. Calibration changes, sensor installation problems, and ambiguous weather events may require physical inspection.

The original dataset is not included in this repository because it was provided for the assignment only.
