# PlumberCLI 🔧

**Pipeline AI Agent Project Initializer**

PlumberCLI é uma ferramenta de linha de comando para inicializar projetos de agentes de IA em modelo de pipeline, com uma interface interativa moderna e elegante.

---

## Instalação

### 1. Instale o pacote

Abra o terminal (CMD ou PowerShell) dentro da pasta `plumbercli` e rode:

```
pip install .
```

### 2. Adicione o Scripts do Python ao PATH (Windows)

Este é o passo que mais causa problema no Windows. O `pip` instala o comando
`plumber.exe` numa pasta que o Windows não conhece por padrão.

**Descubra onde está essa pasta:**

```
python -c "import sys; print(sys.prefix + '\\Scripts')"
```

Você verá algo como:
```
C:\Users\SeuNome\AppData\Local\Programs\Python\Python312\Scripts
```

**Adicione essa pasta ao PATH:**

1. Pressione `Win + R`, digite `sysdm.cpl` e Enter
2. Aba **Avançado** → botão **Variáveis de Ambiente**
3. Em **Variáveis do usuário**, clique em `Path` → **Editar**
4. Clique **Novo** e cole o caminho que você copiou acima
5. Clique **OK** em tudo e **feche e reabra** o terminal

**Verifique:**

```
plumber version
```

Se aparecer `PlumberCLI v1.0.0`, está funcionando.

---

### Alternativa mais simples: usar python -m

Se não quiser mexer no PATH, você pode sempre rodar assim:

```
python -m plumbercli.main
```

---

### Alternativa recomendada: pipx

O `pipx` instala ferramentas CLI em ambientes isolados e cuida do PATH automaticamente:

```
pip install pipx
pipx ensurepath
```

Feche e reabra o terminal, depois:

```
pipx install .
plumber version
```

---

## Uso

```
plumber          # menu interativo principal
plumber new      # inicia criação de projeto diretamente
plumber help     # ajuda sobre o framework
plumber version  # versão
```

> **Dica:** Use o **Windows Terminal** ou o **PowerShell** para melhor experiência visual com as cores e ícones do PlumberCLI.

---

## O framework de pipeline

| Componente | Descrição |
|---|---|
| **Agente Mestre** | Orquestrador da pipeline (`0-master.agent.md`) |
| **Subagentes** | Executam partes da tarefa, gerando artefatos |
| **Skills** | Capacidades reutilizáveis pelos agentes |
| **Artefatos** | Saídas: textos, mídia, código, documentação |

### Estrutura gerada

```
meu-projeto/
├── .github/
│   ├── agents/
│   │   ├── 0-master.agent.md
│   │   ├── 1-agente-um.agent.md
│   │   └── 2-agente-dois.agent.md
│   ├── skills/
│   │   └── minha-skill/
│   │       └── SKILL.md
│   └── knowledge/
│       └── .gitkeep
├── artifact/    (.gitkeep)
├── input/       (.gitkeep)
├── dependencies/(.gitkeep)
├── rag/         (.gitkeep)
└── .gitignore
```

---

## Requisitos

- Python 3.10+
- Windows Terminal ou PowerShell (recomendado para cores)

---

## Licença

MIT
