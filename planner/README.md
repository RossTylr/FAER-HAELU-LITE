# The planner app

This app shows how one medical treatment facility spends its time against a list of casualties. You set out the
facility, you write or draw the casualties, and the app plays the one against the other and shows what every table,
team, bay, ward bed, ventilator and ambulance was doing in each minute, who waited, and what they waited for. It runs in
a browser on your own computer. The playing is done by the engine in this repository; the app adds nothing to it.

Every figure it shows is synthetic model output. It never chooses, ranks or recommends a facility, it says nothing
about what happens to a patient, and it measures no wait against a time standard.

## Starting it

From the top folder of the repository, with Python 3.11 or later:

```sh
pip install -r planner/requirements.txt
streamlit run planner/app.py
```

## What it opens with

It opens with a worked example: four laydowns and one list. Three of the laydowns are kept in `designs/` like any you
save yourself. The fourth and the list come with the app and are kept in `planner/examples/`. The list, *three days,
seed 18*, is twelve casualties drawn at four a day for three days, with seed 18.

*One bay* is one table, one critical care bay with one nurse, one ventilator and two ambulances. One casualty is
waiting at minute 2,023, halfway from the first arrival to the last, and three are waiting just before the last one
arrives at minute 3,775, so the page says that capacity was exceeded, and from minute 2,305. *Two bays* adds a second
bay and a second nurse, and nobody is waiting at either of those two minutes. *Two bays, one ambulance* takes one
ambulance away and shows what "blocked" looks like: twice a casualty is ready to leave while the ambulance is out, and
the bay cannot be used until it is back, for 176 minutes in all. *One bay and a ward* adds to the first of them a ward
of one bed and one surge place. Nobody is waiting at either of those two minutes there, and for 375 minutes in all two
casualties are in the ward, one of them beyond its bed.

Compare opens with the first two side by side, and either of the others can be added there. None of the four is a
recommendation. If you change one of these laydowns, or the list, and save it under the same name, the app opens with
it as you saved it from then on. If any of these files is not there, the app opens on the hand case `01_110` instead.

## The four pages

Every page has the same head: the four pages, the laydown and the list in hand, and how the run of the one against the
other stands.

**Read** plays the laydown in hand against the casualties in hand and shows the run. It opens with one sentence: what
stood blocked, or free but wanted, for the most unit-minutes, and for want of what. Four figures follow, and how the
run ended. Below that are the lanes: a row for each unit of each place and thing, coloured and patterned by what it was
doing, with the casualties who waited above them. Click a block or a wait, or choose a stretch from the list, and
the page sets out the chain behind it: what was full and who held it, what stood idle because of it, and who
waited. Under the chart is the account, where the minutes of every resource, less any that were drawn of staff
beyond those present, add up to what the facility has of it times the length of the run. A bar to each place and thing
shows the same minutes in the fills and patterns of the lanes. "The four facts in full" opens the longer sentences.

A run with too much in it for that, such as a few days of casualties, is drawn by its shares. Time is cut into
equal intervals. In each, a lane is filled from its foot with how the minutes of its units were spent, and above
the lanes stands how many casualties of each priority were waiting. The stretch you choose is then drawn by itself
underneath, with the waits of the casualties it is about, fifteen of them at the most.

**Laydown** holds every figure of the facility: tables, surgical teams, bays, ventilators, nurses and doctors,
ambulances and their round trip, turnarounds, and the policy it is run by. The laydowns of the hand cases are the
owner's and cannot be changed. Copy one under a name of your own and change that. If what you have set out cannot be
played, the page says which figure is at fault and why. What you type is never changed for you.

A ward is added there, or taken away, by a button. One that is added has no figure in it until you write its beds, its
surge places, its turnaround, and the minutes after which a casualty in critical care is fit to step down to it. You
do not write the route that casualties take. The app chooses it, by the kinds of place the laydown holds, from the
routes that are kept in `data/`, and one line on the page says which it is and why. A laydown whose kinds of place no
route plays together is not played, and the page names the kind that is lacking.

**Casualties** holds the list. You can write it a row at a time, or draw it: say how many a day, for how many days,
in what mix of priorities and kinds, and give a seed. A draw makes up to 300 casualties. The same figures and the
same seed always draw the same list. Priority says who goes first when two casualties want the same thing. The
level of care says what kind of place a casualty needs after surgery. Neither is worked out from the other.

**Compare** puts two or three laydowns side by side against one list. It says which figures differ between them,
how the time of each resource differs, and what the waits in each were short of. When two laydowns differ in more
than one figure, it says that a difference between their runs cannot be put down to one of them alone. They need not
hold the same kinds of place: where one has no ward, "no ward" stands for each figure of it, and the page says which
of them goes by which route. Names are not compared. Nor, of a laydown, is a figure that changes nothing in its run:
how many staff admission after surgery asks for, while nobody waits for staff, and which levels of care a bay gives,
where there is a ward.

## What it says of a run

A run is told in one of five ways. It is **complete** when every casualty has left. It is **locked** when
casualties are still waiting and nothing further is due to happen, so that nothing will ever come free; the page
names who waits for what, and who holds it. It is **cut short** when it is read to a minute at which it was still
going. **Capacity exceeded** is said when more casualties were waiting just before the last one arrived than at the
minute halfway from the first arrival to the last; the page gives the minute from which somebody was waiting all the
time until then, and says that arrivals outran the facility from that minute, which is all that this shows. And a
list of fewer than ten casualties, or one whose casualties all arrive in one minute, is called **too short to
judge**.

## The words on the lanes

A place is **working** while care or work goes on in it, and **reserved** while it is held for a casualty who is
not there yet. It is **blocked** when the casualty in it is ready to move on and cannot, because what comes next is
not free. **Turnaround** is being made ready with nobody in it, and **off** is not yet open. What is left is
**free**. Part of that is **free but wanted**: a waiting casualty has asked for it, and is short of something else,
so it stands idle all the same. That is never said of a kind of staff that is measured, as is told below, because
nobody waits for it. A request is given whole or not at all, which is why one full bay can leave a table and a team
idle.

**Surge** is said of a ward: more casualties are in it than it has beds, so that one or more are in its surge places.
It is a part of the time in which the ward is working or blocked, and no state of its own, so the minutes still add up.
A strip under the lane of a ward that has surge places marks it, and the account counts it in a column beside the
states.

A lane is a pool and not a particular bed. The record says how many bays are held and for whom, never which.

## What to bear in mind

On every page *staff* means nurses and doctors. A surgical team is a thing, as a table is: it has a lane, and a
casualty can wait for one. Whether a casualty can wait for a nurse or a doctor is set in `data/pools.toml`, a row to
each of the two, and the pages say which it is. A kind whose row says `limits = false` is measured: nobody waits for
it, and what is drawn of it beyond those present is counted on Read as short. Any other kind limits: a casualty waits
until enough of them are free, and a facility with few of them can lock.

A laydown in this app is one theatre, one critical care module, a ward or none, and one kind of platform for now;
there is no resuscitation. Where there is a ward, a casualty who needs ward care goes to it and never to the bay,
however full the ward is. One in the bay who is not ventilated steps down to the ward once it is fit to, or stays, with
the bay blocked, until there is room. A laydown file may write out a route of its own. The app keeps it, plays the
laydown by it, and adds or takes away no kind of place there; the pages say so, and that they tell the settings as the
standard route uses them. If that route takes nobody to one of the kinds of place the laydown holds, the laydown is not
played, and the page names the kind. Durations and needs are planning placeholders, and a type of casualty is only a
label on a row of them.

## Where your work is kept

"Save" writes a laydown to `designs/` and a list to `streams/`, each as one TOML file that can be read, copied and
sent to somebody else. Nothing else is kept: what you have not saved is gone when the browser tab is closed. The
app never writes in `cases/`, where the owner's hand cases stand, nor in `planner/examples/`.

## How it looks

Every colour, size and space is written once, in `planner/ui/tokens.py`; `planner/ui/` also has the style sheet and the
blocks that pages are built of, and no page styles itself. The theme is in `planner/.streamlit/config.toml`. The
typeface is IBM Plex, which comes with the app in `planner/static/fonts/` with its licence, so nothing is fetched.

## Its tests

```sh
python3 -m pytest planner/tests -q
```

They need pytest beside what is in `planner/requirements.txt`. One of them checks, for every case the engine plays,
that the minutes of each resource add up; others count the figures again from the record, a minute at a time.
