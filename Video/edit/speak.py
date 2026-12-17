from pathlib import Path
import numpy as np
import json
import soundfile as sf
from kokoro_onnx import Kokoro
script=[
  [
    0.25,
    6.85,
    "Can a wearable patch track levodopa as it rises and falls between doses for Parkinson\u2019s disease?"
  ],
  [
    7.18,
    14.75,
    "Thirty-seven hydrogel needles collect fluid beneath the skin. A separate flat sensor could simplify fabrication."
  ],
  [
    15.18,
    22.75,
    "In this concept, the patch sits flat against the skin, with the gel tips underneath and the sensor on top."
  ],
  [
    23.2,
    30.76,
    "We assume three hundred fifty micrometers of contact. The tips absorb water from interstitial fluid first."
  ],
  [
    31.16,
    40.77,
    "The first minute has passed. Watch levodopa diffuse through the hydrated gel and across the backing, toward the flat electrode."
  ],
  [
    41.18,
    49.75,
    "An enzyme converts levodopa into dopaquinone. The flat electrode reduces this product, generating a current."
  ],
  [
    50.22,
    58.76,
    "In the baseline simulation, the flat sensor produced just twenty-two percent of the peak current from coated needles."
  ],
  [
    59.1,
    67.88,
    "With shorter needles, wider tips and twice the assumed diffusivity, the flat sensor reached thirty-eight percent of its matched control."
  ],
  [
    68.1,
    72.88,
    "In this design, current peaks almost eleven minutes after the input."
  ],
  [
    73.22,
    77.82,
    "At eighty minutes the input is zero, but current remains."
  ],
  [
    78.02,
    82.85,
    "The signal dips, then rises again with the smaller second pulse."
  ],
  [
    83.22,
    89.08,
    "After two equal pulses, the model predicts recovery in just under ten minutes."
  ],
  [
    89.41,
    95.67,
    "The next test is whether a two-to-one hydrogel blend delivers that speed without losing strength."
  ]
]
Path('script.json').write_text(json.dumps(script,indent=2))
kokoro=Kokoro('.speech/kokoro-v1.0.onnx','.speech/voices-v1.0.bin')
for ix,(start,end,txt) in enumerate(script):
 if __import__('sys').argv[1:] and str(ix) not in __import__('sys').argv[1:]:continue
 voice='af_heart'
 txt=txt.replace('levodopa','levo-dopa').replace('dopaquinone','dopa-quinone')
 a,rate=kokoro.create(txt,voice=voice,speed=1.015,lang='en-us')
 p=np.where(abs(a)>.005)[0];a=a[max(0,p[0]-500):p[-1]+1700];dur=len(a)/rate
 print(ix,rate,round(dur,3),end-start,round(dur/(end-start),3),flush=True)
 sf.write('narr%d.wav'%ix,a,rate)
