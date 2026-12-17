"""Kokoro: lê uma lista [{"texto","voz","arq"}] da entrada e grava um WAV por fala. Escreve uma linha por fala pronta."""
import json, sys
import soundfile as sf
from gerar import falar

for x in json.load(sys.stdin):
    sf.write(x["arq"] + ".tmp", falar(x["texto"], x["voz"])[0], 24000, format="WAV", subtype="PCM_16")
    print(x["arq"], flush=True)
