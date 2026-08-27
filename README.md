# EEG Interview Experiment with Event Triggering

## Overview

This project is a Python-based interview experiment interface designed for EEG data collection using the RMS EEG Maximus 32 system.

The experiment presents interview-style questions with different difficulty levels and records the participant's confidence response. The system also integrates an Arduino-based hardware trigger to synchronize valid participant actions with EEG recordings.

## Features

- Python and Pygame-based experimental interface
- Randomized interview question presentation
- Easy, Medium, and Hard difficulty cues
- Fixation point and controlled experiment flow
- Confidence-rating wheel with 10 response options
- Mouse-click detection for participant responses
- Reaction-time measurement in milliseconds
- Response data stored in CSV format
- Timestamp recording for valid participant actions
- USB serial communication using PySerial
- Arduino-based event-trigger generation
- Hardware trigger mechanism for EEG event marking
- Designed for synchronization with RMS EEG Maximus 32 recordings

## System Workflow

```text
Participant
     ↓
Pygame Interview Interface
     ↓
Valid Mouse Click
     ↓
Python / PySerial
     ↓
USB Serial Communication
     ↓
Arduino
     ↓
Trigger Mechanism
     ↓
EEG Event Marker
     ↓
RMS EEG Maximus 32
