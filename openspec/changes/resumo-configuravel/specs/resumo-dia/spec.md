## ADDED Requirements

### Requirement: Summary time chosen by the person
The system SHALL send the daily summary at the person's chosen time in their timezone, defaulting to 20:45, and MUST only accept times between 12:00 and 23:55.

#### Scenario: Default time
- **WHEN** a person never chose a time and did something in the day
- **THEN** the summary is sent from 20:45 local time

#### Scenario: Late chosen time
- **WHEN** a person chose 23:00
- **THEN** the summary is sent at 23:00, even though it is after 21:00

### Requirement: Opt-out and default on
The system SHALL keep the summary on for people who do not answer and MUST never turn an explicit opt-out back on.

#### Scenario: Account merge
- **WHEN** two accounts are merged and one had the summary off
- **THEN** the surviving account keeps it off

### Requirement: At most one summary per day
The system SHALL send at most one summary per person per day, and closing the day MUST stay at 23:55.

#### Scenario: Time changed after sending
- **WHEN** the person moves the time later after receiving today's summary
- **THEN** no second summary is sent for that day

### Requirement: Single question across channels
The system SHALL ask about the summary at most once across WhatsApp, portal and Muse, and MUST record it as asked only when the question is actually shown.

#### Scenario: Asked in the portal
- **WHEN** the portal showed the question
- **THEN** WhatsApp and Muse do not ask again

#### Scenario: Features off
- **WHEN** the day closing or the single game is off
- **THEN** nothing is asked and nothing is recorded

### Requirement: Commands without AI
The system SHALL handle "RESUMO HH:MM", "SEM RESUMO" and "COM RESUMO" without AI.

#### Scenario: Change time
- **WHEN** a registered person sends "RESUMO 20:00"
- **THEN** the summary is turned on at 20:00 and the person gets a confirmation

### Requirement: Web and Muse configuration
The system SHALL expose the preference in the portal and through a Muse tool that MUST require write permission.

#### Scenario: Muse without write permission
- **WHEN** a Muse connection without write permission calls set_daily_summary
- **THEN** nothing changes
