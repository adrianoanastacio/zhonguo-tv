#!/usr/bin/env bash
# Liga o servidor de legendas para a TV. Ctrl+C desliga.
# Usa a chave guardada em ~/.openrouter.env; se ela não valer, pede outra, que não aparece nem é salva.
set -euo pipefail
aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
venv="$(pipx environment --value PIPX_LOCAL_VENVS)/whisper-ctranslate2"
nv="$(ls -d "$venv"/lib/python3*/site-packages/nvidia)"
export LD_LIBRARY_PATH="$nv/cublas/lib:$nv/cudnn/lib"
export LEGENDA_HOST="${LEGENDA_HOST:-192.168.1.200}"           # IP deste PC
export LEGENDA_CLIENTES="${LEGENDA_CLIENTES:-192.168.1.193,192.168.1.200}"   # só a TV e este PC
verificar() {   # pergunta ao OpenRouter se a chave vale; a chave vai pela entrada, não aparece na lista de processos
  printf 'header = "Authorization: Bearer %s"\n' "$1" | curl -s -m 15 -o /dev/null -w '%{http_code}' -K - https://openrouter.ai/api/v1/key || true
}
# mostra quanto a chave e a conta ainda podem gastar (só os números)
saldo() {
  for c in key credits; do
    printf 'header = "Authorization: Bearer %s"\n' "$LEGENDA_API_KEY" | curl -s -m 8 -K - "https://openrouter.ai/api/v1/$c" | python3 -c '
import json, sys
try: d = json.load(sys.stdin).get("data") or {}
except Exception: d = {}
v = lambda x: "sem limite" if x is None else f"US$ {x:.4f}"
if sys.argv[1] == "key":
    if "usage" in d: print("Chave: limite", v(d.get("limit")), "| ainda pode gastar", v(d.get("limit_remaining")), "| já gastou", v(d["usage"]))
    else: print("Não consegui ler os dados da chave.")
elif "total_credits" in d: print("Conta: saldo", v(d["total_credits"] - d["total_usage"]))
else: print("Conta: esta chave não pode ver o saldo. Veja em openrouter.ai/settings/credits")' "$c"
  done
}
# primeiro tenta a chave que você guardou em ~/.openrouter.env
if [ -z "${LEGENDA_API_KEY:-}" ] && [ -f ~/.openrouter.env ]; then
  guardada="$(. ~/.openrouter.env >/dev/null 2>&1; printf %s "${OPENROUTER_API_KEY:-}" | tr -cd 'A-Za-z0-9_-')"
  cod="$(verificar "$guardada")"
  if [ "$cod" = 200 ]; then echo "Chave guardada aceita."; export LEGENDA_API_KEY="$guardada"
  else echo "A chave guardada em ~/.openrouter.env não passou (li ${#guardada} caracteres, resposta: $cod)."; fi
fi
while [ -z "${LEGENDA_API_KEY:-}" ]; do
  read -rsp "Cole a chave do OpenRouter (ela não vai aparecer) e aperte Enter: " chave || exit 1; echo
  chave="$(printf %s "$chave" | tr -cd 'A-Za-z0-9_-')"
  cod="$(verificar "$chave")"
  case "$cod" in
    200) echo "Chave aceita."; export LEGENDA_API_KEY="$chave" ;;
    401|403) echo "Chave RECUSADA pelo OpenRouter (li ${#chave} caracteres). Copie a chave inteira e tente de novo." ;;
    *) echo "Não consegui conferir a chave (resposta: $cod). Veja a internet e tente de novo." ;;
  esac
done
saldo || true
exec "$venv/bin/python" "$aqui/${1:-servidor.py}"
