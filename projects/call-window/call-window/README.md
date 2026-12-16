# Call Window

Find a time for a call between two cities without sharing either person's calendar. The speaker gives the same instant in each local time and names both dates if the call crosses the international date line.

## Suggested trigger words

- "Find a call window"
- "Compare working hours"
- "Find a time to talk"

## Setup

This English-language prototype uses Python's standard `zoneinfo` module with a current IANA time zone database. It needs no external API key, contacts, calendar access or location permission. The calculation itself does not connect to a network. Speech input and output use the host's normal OpenHome voice services.

## How it works

After the trigger, say two cities. You can add a duration of 15, 30, 45, 60, 90 or 120 minutes, and choose today, tomorrow, a named weekday, this week or next week. The default is a 30-minute call in the next seven local dates including today. The first city sets the date window. Say “from New York” to make New York the first city.

The search uses Monday to Friday in both cities, from 9 AM to 5 PM, and leaves at least ten minutes to get ready. Saying “extended hours” widens both windows to 8 AM through 8 PM. The search compares actual instants in 15-minute steps, so different daylight-saving dates and offsets like Kathmandu's work without hard-coded hour differences. It favors convenient start times on the first date where a full call fits.

## Example conversation

With March 8, 2027 as the reference date:

> **User** “Find a call window.”
>
> **Assistant** “Which two cities should I compare? You can say New York and London next week, or say stop.”
>
> **User** “New York and London next week.”
>
> **Assistant** “For a 30-minute call on Monday, March 15, try 11 AM in New York. That's 3 PM in London, within 9 to 5 in both cities.”

## Limits

The prototype recognizes a fixed list of 95 cities and selected aliases in English. London means London in the UK. Weekdays and office hours are assumptions. It does not check public holidays or real availability, book a call, or interpret arbitrary time restrictions. Use the supported date and duration phrases above. It offers one retry if it cannot identify two cities. “Stop”, “cancel” or silence return control to the main conversation.

## Verification

The local harness uses synthetic speech transcripts and simulated SDK objects. Date and time calculations use real IANA data. A real OpenHome Live Editor session and human review are outstanding. This independent demo has not been submitted to the OpenHome Marketplace.
