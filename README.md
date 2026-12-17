# zhonguo-tv

Douyin na TV Samsung com legendas e dublagem em português. Um PC com Ubuntu faz o trabalho pesado e a TV mostra o resultado.

- **`legendas-tv/app-tv`**: o app da TV (Tizen), versão modificada do [titlog/douyin-tizen](https://github.com/titlog/douyin-tizen).
- **`legendas-tv/servidor.py`**: ouve o vídeo (Whisper), lê as legendas escritas na tela, traduz e entrega à TV.
- **`legendas-tv/dublagem.py`**: dubla os vídeos pedidos na TV. Uma IA assiste ao vídeo, outra (a "diretora", em `diretora.py`) decide quem fala cada frase e escolhe as vozes.
- **`legendas-tv/quem`**: acha o instante em que cada frase foi dita.
- **`legendas-tv/voz`**: a voz grátis do PC (Kokoro).

## Como ligar

1. Instale `ffmpeg` e, com o pipx, `whisper-ctranslate2`. O reconhecimento de fala usa uma placa NVIDIA.
2. Crie três ambientes Python dentro de `legendas-tv`: `ocr-venv` (`rapidocr onnxruntime opencv-python-headless`), `quem/venv` (`onnxruntime sherpa-onnx pypinyin numpy`) e `voz/venv` (`kokoro-onnx soundfile onnxruntime`).
3. Guarde a chave do [OpenRouter](https://openrouter.ai) em `~/.openrouter.env`, na linha `OPENROUTER_API_KEY=...`. Nunca a coloque nesta pasta.
4. Troque os IPs pelos da sua rede em `legendas-tv/iniciar.sh` (PC e TV) e em `legendas-tv/app-tv/js/config.js` (PC).
5. Rode `bash legendas-tv/iniciar.sh` e instale o app na TV em modo de desenvolvedor.

Os modelos de IA não estão aqui por causa do tamanho: `voz/modelo`, `voz/genero.*` e `quem/modelos` precisam ser obtidos à parte. Por isso uma cópia nova deste repositório ainda não funciona sozinha.

A tradução e as vozes pagas gastam créditos do OpenRouter. O limite mensal da dublagem é US$ 5 e muda com a variável `DUBLAR_LIMITE`.

## Testes

Usam serviços simulados e não gastam nada:

    node legendas-tv/testes/janela.js
    node legendas-tv/testes/fila.js

## Licenças

O app da TV vem do douyin-tizen, © 2026 titlog, licença MIT (`legendas-tv/app-tv/LICENSE`). As bibliotecas em `app-tv/js/vendor` têm as próprias licenças na mesma pasta. `quem/byte_utils.py` vem do fairseq (© Facebook, MIT).

Projeto pessoal, sem ligação com o Douyin nem com a Samsung.
