# HAWK repeatable hardware evaluation protocol

## Purpose
Define a controlled process for collecting comparable observations before running the HAWK analysis.

## Preparation
1. Record manufacturer/model identifier, device class, SoC/CPU, RAM, storage, firmware/BIOS, operating system, power mode and cooling setup.
2. Record benchmark/tool name and exact version, workload ID, settings, run date/time and operator.
3. Record ambient temperature, battery state / AC state, background process state and whether the device was idle before the test.
4. Use a stable surface, unobstructed vents and the same adapter / power mode for comparable trials.

## Execution
1. Reboot or return device to a documented baseline; allow a defined idle/cool-down interval.
2. Record one idle observation, then execute the same benchmark workload and duration.
3. Collect CPU score, memory bandwidth, storage throughput, sustained score, load power, peak temperature, throttling events and test errors where the tool/device exposes them.
4. Repeat at least five times for the HAWK demonstration protocol; the analyzer minimum is three. Preserve each run as a separate row.
5. Avoid mixing benchmark versions, workload settings or operating modes within one device group.
6. Preserve raw logs and the instrument/tool calibration information where relevant.

## Environmental controls
For mobile tests, document room temperature and cooldown. MLPerf Mobile research guidance discusses a 20–25 °C room-temperature range, ventilation and cooldown intervals; follow the current official procedure for any MLPerf-compliant run. Do not apply that recommendation as a universal rule for every hardware workload.

## Analysis and release gate
- Validate input completeness and units.
- Aggregate repeated runs with medians and IQR; report CV to expose variation.
- Compare devices only inside a meaningful cohort and with a common workload/procedure.
- Publish source provenance and distinguish measured, public, estimated and synthetic data.
- Do not interpret HAWK relative risk as failure probability or safety certification.
