# Modules in use

The workshop's machines are joined by a wired network of small modules. Two of them are
built and working: a scanner arm and an energy monitor. The junction module that ties
them together is drawn, and its wiring is shown here at revision B.

## Scanner arm

![The scanner arm over its turntable](images/scanner-arm-in-use.jpg)

A camera on a servo arm over a turntable, the scanning Fab-mod (V.Scanner). Its two
Feetech serial servos share one data line from a Waveshare Bus Servo Adapter (A); each
servo takes its 12 V separately.

![The servo bus wiring](images/scanner-servo-wiring.jpg)

## Ener-mod: an energy monitor

![The Ener-mod beside a breaker panel](images/ener-mod-in-use.jpg)

The Ener-mod (V.Fuse4) measures a breaker panel's circuits with clamp-on current
transformers and two AC reference inputs, read by an ADS131M08 analog front end. Below is
how the converter connects to an ESP32-P4; the conditioning circuits are not shown.

![The converter's connections](images/ener-mod-adc-wiring.jpg)

## Uni-mod wiring, revision B

[`uni-mod-wiring-rev-b.pdf`](uni-mod-wiring-rev-b.pdf): the junction module's wiring and
connector map. A gigabit switch joins two HARTING ix Industrial jacks and the module's
own network controller, with a separate two-wire 5 V bus. Revision B is a prototype map:
as the sheet says, the switch's header pin order and magnetics are not yet verified.
Since this sheet, the network controller has changed to an Adafruit W5500 board.
