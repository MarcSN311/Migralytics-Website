"""Generate a synthetic MigraLytics export (episodes + day logs + intakes) for the website.

The columns match the app's CSV export (src/utils/csv.ts, src/services/storage.ts in the app repo).
The data is invented: one person, one year, with a mild built-in link between short sleep,
falling air pressure and next-day attacks, so the example analyses have something to find.
Run: python3 tools/make_sample_data.py
"""
import csv
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

random.seed(311)
TZ = "Europe/Berlin"
ZI = ZoneInfo(TZ)
OUT = Path(__file__).resolve().parent.parent / "sample"
START, END = date(2025, 12, 1), date(2026, 11, 29)

EPISODE_HEADERS = [
    'id', 'date', 'startTime', 'endTime', 'timeZone', 'startTimeLocal', 'endTimeLocal', 'kind', 'headacheType', 'headacheTypeOther', 'intensity',
    'initialIntensity', 'intensityChanges', 'intensityChangesIso',
    'impairment', 'bedRest', 'emergencyVisit', 'ongoing', 'incomplete', 'recurrenceOf',
    'aura', 'auraTypes', 'auraStartTime', 'auraEndTime', 'auraStartTimeLocal', 'auraEndTimeLocal',
    'warningSigns', 'warningSignsStartTime', 'warningSignsStartTimeLocal', 'postdromeSymptoms', 'postdromeEndTime',
    'postdromeEndTimeLocal',
    'painLocations', 'painSide', 'reliefMeasures', 'reliefEffect', 'suspectedTriggers',
    'nausea',
    'vomiting', 'lightSensitivity', 'soundSensitivity', 'dizziness', 'fatigue',
    'neckStiffness', 'lowMood', 'nervousness', 'eyePain', 'cravings', 'swollenSinuses',
    'odorSensitivity', 'wordFindingDifficulties', 'scalpPain', 'tingling',
    'throbbingHeadache', 'viseLikeHeadache', 'lossOfAppetite', 'aversionToDrinking',
    'circulatoryProblems', 'feelingTooWarm', 'exhaustion', 'needForSleep', 'limbPain',
    'customSymptoms', 'suddenWorstOnset', 'fever',
    'medication', 'notes', 'weather', 'weatherConditions', 'weatherPressure', 'weatherPressureMsl',
    'weatherPressureSurface', 'weatherTemperature', 'weatherHumidity', 'weatherNotes',
    'stressLevel', 'stressNotes',
    'locationLabel', 'locationLatitude', 'locationLongitude',
    'midasMissedWork', 'midasReducedWork', 'midasMissedHousehold', 'midasReducedHousehold', 'midasMissedSocial',
    'createdAt',
]
DAY_HEADERS = [
    'date',
    'morningSource', 'morningCompletedAt', 'morningTimeZone', 'bedTime', 'bedTimeLocal', 'wakeTime', 'wakeTimeLocal',
    'sleepQuality', 'wokeWithHeadache',
    'eveningSource', 'eveningCompletedAt', 'eveningTimeZone', 'headStatus', 'mealsSkipped', 'longFastingGap', 'fluids',
    'caffeine', 'alcohol', 'exercise', 'stressLevel', 'screenTimeHigh', 'notes', 'detailsPending',
    'locations', 'updatedAt',
]
INTAKE_HEADERS = [
    'id', 'date', 'takenAt', 'name', 'medicationId', 'dose', 'status', 'efficacy',
    'episodeId', 'scheduledSlot', 'source', 'createdAt', 'timeZone', 'takenAtLocal',
]


def iso(dt_local: datetime) -> str:
    return dt_local.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def local(dt_local: datetime) -> str:
    return dt_local.strftime('%Y-%m-%dT%H:%M')


def days():
    d = START
    while d <= END:
        yield d
        d += timedelta(days=1)


# Daily context: sleep, stress, pressure (smooth random walk with weather fronts).
ctx = {}
pressure = 1016.0
for d in days():
    pressure += random.gauss(0, 3.2) + (1015 - pressure) * 0.15
    sleep_h = max(4.0, min(9.5, random.gauss(7.1, 0.9)))
    ctx[d] = {
        'sleep': round(sleep_h * 4) / 4,
        'stress': random.choices([1, 2, 3, 4, 5], [3, 4, 3, 2, 1])[0],
        'pressure': round(pressure, 1),
        'caffeine': random.choices([0, 1, 2, 3], [1, 4, 3, 1])[0],
        'alcohol': random.random() < 0.12,
        'logged': random.random() < 0.82,
    }

TRIPTAN = ('med-suma', 'Sumatriptan 50 mg')
IBU = ('med-ibu', 'Ibuprofen 400 mg')
episodes, intakes, attack_days = [], [], {}
for d in days():
    prev = ctx.get(d - timedelta(days=1))
    drop = (prev['pressure'] - ctx[d]['pressure']) if prev else 0
    p = 0.075
    if prev and prev['sleep'] < 6.25:
        p += 0.11
    if drop > 5:
        p += 0.09
    if ctx[d]['stress'] >= 4:
        p += 0.04
    if d.weekday() == 5:
        p += 0.03
    if random.random() > p or d in attack_days:
        continue
    kind = 'migraine' if random.random() < 0.74 else 'headache'
    hour = random.choices(range(5, 22), [3, 6, 7, 6, 5, 4, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1])[0]
    start = datetime(d.year, d.month, d.day, hour, random.choice([0, 10, 20, 30, 40, 50]), tzinfo=ZI)
    dur = random.uniform(5, 30) if kind == 'migraine' else random.uniform(2, 9)
    end = start + timedelta(hours=dur)
    peak = random.choices([1, 2, 3, 4], [3, 5, 4, 1] if kind == 'migraine' else [6, 4, 1, 0])[0]
    eid = str(uuid.UUID(int=random.getrandbits(128)))
    e = {h: '' for h in EPISODE_HEADERS}
    nausea = kind == 'migraine' and random.random() < 0.6
    e.update({
        'id': eid, 'date': d.isoformat(), 'startTime': iso(start), 'endTime': iso(end), 'timeZone': TZ,
        'startTimeLocal': local(start), 'endTimeLocal': local(end), 'kind': kind,
        'headacheType': '' if kind == 'migraine' else random.choice(['tension', 'tension', 'other']),
        'intensity': peak, 'initialIntensity': max(1, peak - random.choice([0, 1])),
        'impairment': min(3, peak - 1 + random.choice([0, 0, 1])), 'bedRest': str(peak >= 3 and random.random() < 0.5).lower(),
        'aura': str(kind == 'migraine' and random.random() < 0.22).lower(),
        'painSide': random.choice(['left', 'right', 'both', 'left']),
        'painLocations': random.choice(['left temple', 'right temple', 'left eye; left temple', 'both forehead']),
        'nausea': str(nausea).lower(), 'vomiting': str(nausea and random.random() < 0.2).lower(),
        'lightSensitivity': str(kind == 'migraine' and random.random() < 0.8).lower(),
        'soundSensitivity': str(kind == 'migraine' and random.random() < 0.55).lower(),
        'fatigue': str(random.random() < 0.4).lower(),
        'weatherPressureMsl': ctx[d]['pressure'], 'weatherPressure': ctx[d]['pressure'],
        'weatherPressureSurface': round(ctx[d]['pressure'] - 61.5, 1),
        'weatherTemperature': round(random.gauss(11, 7), 1), 'weatherHumidity': random.randint(45, 95),
        'stressLevel': ctx[d]['stress'],
        'locationLabel': 'Home', 'locationLatitude': 52.5, 'locationLongitude': 13.4,
        'createdAt': iso(start + timedelta(minutes=3)),
    })
    if kind == 'migraine' or peak >= 2:
        mid, name = TRIPTAN if kind == 'migraine' and peak >= 2 else IBU
        taken = start + timedelta(minutes=random.randint(10, 150))
        eff = random.choices(['yes', 'partly', 'no'], [5, 3, 2] if mid == 'med-suma' else [3, 4, 3])[0]
        intakes.append({
            'id': str(uuid.UUID(int=random.getrandbits(128))), 'date': d.isoformat(), 'takenAt': iso(taken),
            'name': name, 'medicationId': mid, 'dose': '1', 'status': 'taken', 'efficacy': eff,
            'episodeId': eid, 'scheduledSlot': '', 'source': 'episode', 'createdAt': iso(taken),
            'timeZone': TZ, 'takenAtLocal': local(taken),
        })
        e['medication'] = name
    episodes.append(e)
    dd = d
    while dd <= end.date():
        attack_days[dd] = kind
        dd += timedelta(days=1)

daylogs = []
for d in days():
    c = ctx[d]
    if not c['logged']:
        continue
    wake = datetime(d.year, d.month, d.day, 6, 30, tzinfo=ZI) + timedelta(minutes=random.randint(-30, 60))
    bed = wake - timedelta(hours=c['sleep'])
    eve = datetime(d.year, d.month, d.day, 21, random.randint(0, 59), tzinfo=ZI)
    status = attack_days.get(d, 'none')
    daylogs.append({
        'date': d.isoformat(), 'morningSource': 'checkin', 'morningCompletedAt': iso(wake + timedelta(minutes=20)),
        'morningTimeZone': TZ, 'bedTime': iso(bed), 'bedTimeLocal': local(bed), 'wakeTime': iso(wake),
        'wakeTimeLocal': local(wake), 'sleepQuality': 1 if c['sleep'] < 6 else (2 if c['sleep'] < 7.25 else 3),
        'wokeWithHeadache': 'false', 'eveningSource': 'checkin', 'eveningCompletedAt': iso(eve), 'eveningTimeZone': TZ,
        'headStatus': status, 'mealsSkipped': str(random.random() < 0.1).lower(), 'longFastingGap': 'false',
        'fluids': random.choice([1, 2, 2, 3]), 'caffeine': c['caffeine'], 'alcohol': str(c['alcohol']).lower(),
        'exercise': random.choice(['none', 'none', 'light', 'intense']), 'stressLevel': c['stress'],
        'screenTimeHigh': str(random.random() < 0.3).lower(), 'notes': '', 'detailsPending': '',
        'locations': 'Home (52.5, 13.4)', 'updatedAt': iso(eve),
    })


def write(name, headers, rows):
    with open(OUT / name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=headers, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


OUT.mkdir(exist_ok=True)
episodes.sort(key=lambda e: e['startTime'], reverse=True)
write('migralytics-export-sample.csv', EPISODE_HEADERS, episodes)
write('migralytics-daylogs-sample.csv', DAY_HEADERS, daylogs)
write('migralytics-intakes-sample.csv', INTAKE_HEADERS, sorted(intakes, key=lambda i: i['takenAt']))
print(len(episodes), 'episodes,', len(daylogs), 'day logs,', len(intakes), 'intakes')
