# media//play

[![Versão](https://img.shields.io/github/v/release/Simplify-Codes/media-play?label=vers%C3%A3o)](https://github.com/Simplify-Codes/media-play/releases/latest)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)
![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB)
![Roda offline](https://img.shields.io/badge/IA-100%25%20local-c9f04d)

Assista a cursos e vídeos de outros países **com legenda e dublagem em português**, direto no seu computador.

Você escolhe a pasta do curso e o media//play faz o resto:

- 🎧 **transcreve** o áudio original (inglês);
- 🇧🇷 **traduz** cada frase para português do Brasil;
- 🗣️ **dubla** com voz em português, sincronizada com o vídeo;
- 📱 deixa você **assistir no celular** pelo Wi-Fi de casa.

Tudo roda no seu PC: nada é enviado para a internet e os seus vídeos não são alterados.

---

## Do que você precisa

- **Windows 10 ou 11** (64 bits).
- **Uns 12 GB livres** no disco, para os programas e os modelos de tradução.
- **Internet na primeira vez**, para baixar tudo. Depois funciona offline.
- **Placa de vídeo NVIDIA** é opcional: sem ela funciona igual, só que mais devagar.

---

## Instalação em 3 passos

### 1. Baixe o projeto

**[⬇️ Clique aqui para baixar o media//play (ZIP)](https://github.com/Simplify-Codes/media-play/archive/refs/heads/main.zip)**

Depois, clique com o botão direito no arquivo baixado → **Extrair tudo** e escolha uma pasta (ex.: `Documentos`). Vai aparecer uma pasta chamada `media-play-main`.

<sub>Também dá para baixar pelo botão verde **Code → Download ZIP** desta página, ou uma versão específica em [Releases](https://github.com/Simplify-Codes/media-play/releases).</sub>

### 2. Rode o instalador

Abra a pasta extraída e dê **dois cliques em `instalar.cmd`**.

Ele cuida de tudo sozinho: instala o que faltar, descobre se o seu PC tem placa NVIDIA e cria um atalho na Área de Trabalho.

> ⏳ **Na primeira vez leva de 10 a 30 minutos**, porque baixa alguns GB. Pode deixar rodando.
> Se a internet cair, é só rodar o `instalar.cmd` de novo: ele continua de onde parou.

Durante a instalação o Windows pode perguntar algumas coisas:

| Se aparecer… | Faça isso |
|---|---|
| "O Windows protegeu o computador" | Clique em **Mais informações** → **Executar assim mesmo** |
| "Deseja permitir que este aplicativo faça alterações?" | Clique em **Sim**. É o instalador liberando o acesso pelo celular |

### 3. Abra

Dê dois cliques no atalho **media play** na Área de Trabalho. O navegador abre sozinho com o app.

Para fechar, dê dois cliques em **`stop.cmd`**, na pasta do projeto.

---

## Como usar

### Adicionar um curso

1. Copie o caminho da pasta do curso. No Explorador de Arquivos, clique na barra de endereço e copie, por exemplo `D:\Estudos\React`.
2. Cole no campo da página inicial e clique em **+ Adicionar**.
3. A tela mostra o que está acontecendo: *"Analisando pastas… 12 pastas · 48 vídeos encontrados"*.

Se a pasta tiver **subpastas**, cada uma vira um **módulo** do curso:

```text
D:\Estudos\React\                  →  curso "React"
├── 00-boas-vindas.mp4             →  aula avulsa (aparece primeiro)
├── 01-Introducao\
│   ├── aula 1.mp4                 →  módulo "01 Introducao"
│   └── aula 2.mp4
└── 02-Hooks\
    ├── useState.mp4               →  módulo "02 Hooks"
    └── Extras\bonus.mp4           →  módulo "02 Hooks / Extras"
```

A ordem segue os números dos nomes (`aula 2` vem antes de `aula 10`).
Também dá para adicionar **um vídeo só**, colando o caminho do arquivo.

Formatos aceitos: `.mp4`, `.mkv`, `.avi`, `.mov`, `.webm` e `.m4v`.

### Acompanhar o progresso

Depois de adicionar, o media//play começa a criar as legendas sozinho, uma aula por vez.
No **canto inferior direito** aparece quanto falta: *"Processando aula 3 de 48 · 6%"*. Clique nele para ver os detalhes.

Você pode assistir às aulas que já ficaram **prontas** enquanto as outras são processadas.

> 💡 Leva tempo: cada aula pode levar de alguns minutos até o tempo dela mesma ou mais, dependendo do PC.
> **Feche jogos e programas pesados** enquanto processa, porque eles disputam a placa de vídeo e deixam tudo bem mais lento.

### Assistir com legenda e dublagem

1. Abra o curso e clique numa aula **pronta**.
2. A legenda em português já aparece. Ao lado fica a transcrição completa: clique numa frase para pular até ela.
3. Para ouvir em português, clique em **Gerar dublagem** e, quando terminar, em **Ativar dublagem**.

A dublagem acompanha o vídeo quando você pausa, avança ou muda a velocidade. Dá para voltar ao áudio original quando quiser.

### Remover

Passe o mouse sobre um curso, módulo ou aula e clique no **×** (ou em **Remover módulo**). Uma janela confirma antes de apagar.
Isso apaga só as legendas e o progresso do app: **os seus arquivos de vídeo continuam no computador.**

---

## Assistir no celular 📱

O PC faz o trabalho pesado e o celular (ou tablet) só assiste. Os dois precisam estar **no mesmo Wi-Fi**.

1. Abra o media//play no PC.
2. Na página inicial, aponte a câmera do celular para o **QR code** do painel **Ver no celular**.
   Ou digite no navegador do celular o link que aparece ali, algo como `http://192.168.0.10:8000`.

Pelo celular dá para assistir, gerar dublagem e continuar de onde parou. **Adicionar e remover cursos só pelo PC**, para que ninguém no Wi-Fi mexa nas pastas do seu computador.

**O celular não abre a página?**

- **A rede do Windows precisa estar como "Privada":** *Configurações → Rede e Internet → Wi-Fi (ou Ethernet) → sua rede → Perfil de rede: **Privada***. Em redes públicas (café, faculdade) o acesso é bloqueado de propósito.
- **Se você clicou em "Não" na permissão do instalador,** rode o `instalar.cmd` de novo e clique em **Sim**.
- **Vídeos `.mkv` e `.avi` podem não tocar no celular.** Os `.mp4` funcionam em quase todos os aparelhos.

---

## Dúvidas e problemas comuns

<details>
<summary><b>Está muito lento / parece travado</b></summary>

- Na **primeira aula** o media//play baixa e carrega o modelo de transcrição, o que pode levar alguns minutos. O indicador do canto mostra *"Carregando o modelo de transcrição…"*.
- **Feche jogos, edição de vídeo e outros programas pesados.** Eles ocupam a placa de vídeo, e a tradução fica muito mais lenta. Se o tradutor demorar, o indicador avisa *"Aguardando o tradutor (Ollama)…"*.
- Sem placa NVIDIA, tudo roda no processador e é normal levar mais tempo.

</details>

<details>
<summary><b>O painel "Status da instalação" mostra <code>!!</code></b></summary>

Feche o media//play (`stop.cmd`), rode o **`instalar.cmd`** de novo e abra outra vez. O instalador só refaz o que estiver faltando.

Se aparecer **"Tradutor (Ollama) não respondeu"**, abra o **Ollama** pelo menu Iniciar.

</details>

<details>
<summary><b>Uma aula ficou com "erro"</b></summary>

As causas mais comuns:

- o arquivo de vídeo foi movido, renomeado ou está corrompido;
- o tradutor (Ollama) ficou sem responder por muito tempo, geralmente com a placa de vídeo ocupada por um jogo.

Resolva a causa, remova o curso e adicione de novo.

</details>

<details>
<summary><b>Erro com NVIDIA, CUDA, <code>cublas</code> ou <code>cudnn</code></b></summary>

Atualize o driver da NVIDIA pelo **NVIDIA App** ou pelo site da NVIDIA. Se continuar, use o modo processador: abra o PowerShell na pasta do projeto e rode:

```powershell
.\instalar.cmd -Modo cpu
```

</details>

<details>
<summary><b>Meu PC tem placa AMD</b></summary>

Funciona normalmente. O instalador detecta isso sozinho e usa o processador para a transcrição.

</details>

<details>
<summary><b>O app não abre depois de clicar no atalho</b></summary>

- Na **primeira vez** ele pode levar 1 a 2 minutos para abrir. A janela preta mostra *"na primeira vez pode levar 1-2 minutos"*.
- Se a janela disser que **ainda não foi instalado**, rode o `instalar.cmd`.
- Se mesmo assim não abrir, os detalhes do erro ficam em `.run\backend.err.log`, dentro da pasta do projeto. Mande esse arquivo para quem estiver te ajudando.

</details>

<details>
<summary><b>Como atualizar para uma versão nova?</b></summary>

Baixe o ZIP novo, extraia **por cima** da pasta antiga (escolha a mesma pasta e confirme substituir os arquivos) e rode o `instalar.cmd` outra vez. Os seus cursos e o progresso ficam salvos na pasta `data` e não se perdem.

</details>

---

## Para desenvolvedores

<details>
<summary><b>Como funciona por dentro</b></summary>

1. **Whisper** (`faster-whisper`, modelo `small`) transcreve o áudio original.
2. **Ollama** (modelo `qwen3.5:latest`) traduz cada trecho para português; a transcrição e a tradução rodam em paralelo.
3. **Piper** gera a voz e monta uma faixa WAV alinhada ao tempo do vídeo.
4. O **player** toca o vídeo original e sincroniza a faixa dublada com ele.

Backend em **FastAPI** + **SQLite**; frontend em HTML, CSS e JavaScript puros, sem etapa de build.

```text
backend/app/        API, fila de processamento, Whisper, tradução e dublagem
frontend/           biblioteca, página do curso e player
scripts/            instalador, start e stop (PowerShell)
data/media_play.db  banco SQLite (cursos, legendas, progresso)
data/dubs/          faixas de dublagem geradas
.run/               PID e logs do servidor
config.env          configuração local gerada pelo instalador
```

</details>

<details>
<summary><b>Opções do instalador</b></summary>

```powershell
.\instalar.cmd -Modo cpu      # força o processador
.\instalar.cmd -Modo nvidia   # força a GPU NVIDIA
.\instalar.cmd -SemAtalho     # não cria atalho na Área de Trabalho
```

Passo a passo do que ele faz: instala Python 3.11 e Ollama (via `winget`, ou pelos instaladores oficiais se o `winget` não existir), detecta NVIDIA com `nvidia-smi`, cria o `.venv`, instala `requirements.txt` (CUDA) ou `requirements-cpu.txt`, grava o `config.env`, baixa o modelo do Ollama, cria uma regra de firewall para a porta 8000 só em redes privadas e cria o atalho.

</details>

<details>
<summary><b>Configuração (<code>config.env</code>)</b></summary>

O `start.cmd` lê o `config.env` da raiz. Uma variável por linha, no formato `NOME=valor`. Variáveis já definidas na janela do PowerShell têm prioridade.

| Variável | Padrão | O que faz |
|---|---|---|
| `MEDIA_PLAY_WHISPER_DEVICE` | `cuda` | `cuda` (NVIDIA) ou `cpu` |
| `MEDIA_PLAY_WHISPER_COMPUTE_TYPE` | `float16` em CUDA, `int8` em CPU | Precisão do Whisper |
| `MEDIA_PLAY_WHISPER_MODEL` | `small` | `medium`/`large-v3` transcrevem melhor, mas usam mais memória e tempo |
| `MEDIA_PLAY_HOST` | `0.0.0.0` | `0.0.0.0` libera o acesso pela rede local; `127.0.0.1` restringe a este PC |

</details>

<details>
<summary><b>Instalação manual</b></summary>

Requisitos: Windows 10/11 64-bit, Python **3.11** 64-bit (versões mais novas podem quebrar dependências de IA) e [Ollama](https://ollama.com/download/windows).

```powershell
git clone https://github.com/Simplify-Codes/media-play.git
cd media-play
ollama pull qwen3.5:latest

py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt      # NVIDIA
# ou: .\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt   (AMD/CPU)
```

Crie um `config.env` (veja a tabela acima) e rode `.\start.cmd`. Para parar, `.\stop.cmd`; ele não encerra o Ollama, que pode estar sendo usado por outros programas.

Para rodar o backend direto, com logs no terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

</details>

---

## Encontrou um problema?

Abra uma [issue](https://github.com/Simplify-Codes/media-play/issues/new/choose): tem um formulário em português que pergunta só o necessário.

## Licença e conteúdo

O código é distribuído sob a [licença MIT](LICENSE): você pode usar, modificar e compartilhar à vontade, desde que mantenha o aviso de autoria.

O media//play usa projetos de terceiros, cada um com a sua própria licença: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Ollama](https://github.com/ollama/ollama), o modelo de tradução [Qwen](https://ollama.com/library/qwen3.5), [Piper](https://github.com/OHF-Voice/piper1-gpl) (GPL-3.0) e a voz `pt_BR-faber-medium`. Eles não fazem parte deste repositório: são baixados pelo instalador.

Vídeos, transcrições e traduções pertencem aos respectivos donos dos direitos: use o media//play apenas com conteúdo que você tem permissão para processar.

## Créditos

O projeto foi idealizado e concebido por [Eduardo Ramos](https://github.com/DuXisXl).

A partir da versão **v1.1**, [Ruan Vieira](https://github.com/RuanV-S) passou a desenvolver e aprimorar o projeto, contribuindo para sua evolução contínua.
