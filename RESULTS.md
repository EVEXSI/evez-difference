# EXOMARTYRIC MEASURED RECEIPT

```json
{
  "seed": 20261213,
  "n_systems": 300,
  "n_bits": 10,
  "delta_size": 128,
  "disagreement_rate": 0.125,
  "noise": 0.1,
  "counterfeits_accepted_by_verification": 300,
  "detection": {
    "clean": {
      "R1": 36,
      "R5": 6,
      "T1": 300,
      "T5": 300
    },
    "noisy": {
      "R1": 60,
      "R5": 11,
      "T1": 271,
      "T5": 300
    },
    "shared": {
      "R1": 0,
      "R5": 0,
      "T1": 0,
      "T5": 0
    }
  },
  "controls": {
    "n_single": 10000,
    "false_alarms_single": 1017,
    "n_five": 10000,
    "false_alarms_five": 75,
    "theoretical_five": 0.00856
  },
  "savings_example": {
    "random_observations": 35,
    "random_cost": 35.0,
    "targeted_observations": 1,
    "targeted_cost": 1.0,
    "savings_pct": 97.14
  }
}
```
