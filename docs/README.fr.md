<p align="center">
  <img src="https://raw.githubusercontent.com/samuelrms/omni-ai-cli/main/docs/assets/omni-ai-cli-logo.png" alt="Omni AI CLI" width="440">
</p>

# Omni AI CLI

[![npm](https://img.shields.io/npm/v/omni-ai-cli?color=C4552F)](https://www.npmjs.com/package/omni-ai-cli)
[![downloads](https://img.shields.io/npm/dm/omni-ai-cli?color=1A1714)](https://www.npmjs.com/package/omni-ai-cli)
[![VS Code Marketplace](https://img.shields.io/badge/VS%20Code-Marketplace-1A1714)](https://marketplace.visualstudio.com/items?itemName=samuelrms.omni-ai-cli)
[![Cursor · Open VSX](https://img.shields.io/open-vsx/v/samuelrms/omni-ai-cli?label=Cursor%20%C2%B7%20Open%20VSX&color=C4552F)](https://open-vsx.org/extension/samuelrms/omni-ai-cli)
[![provenance](https://img.shields.io/badge/npm-OIDC%20trusted%20publishing-C4552F)](https://docs.npmjs.com/trusted-publishers)
[![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/samuelrms/omni-ai-cli/badges/coverage.json)](https://github.com/samuelrms/omni-ai-cli/actions/workflows/coverage.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-C4552F.svg)](../LICENSE)
![Plateformes](https://img.shields.io/badge/macOS%20·%20Linux%20·%20Windows-1A1714)
![Langues](https://img.shields.io/badge/pt--BR%20·%20en%20·%20es%20·%20fr-C4552F)

> [Português](../README.md) · [English](README.en.md) · [Español](README.es.md)
>
> **Site web :** [omni.samuelramos.dev](https://omni.samuelramos.dev)

Un terminal de chat qui réunit **Claude Code, Codex, Cursor, Antigravity, Grok, DeepSeek et
OpenRouter** au même endroit. Vous écrivez la question, `ai` décide qui répond et, si
l'outil échoue ou dépasse son quota, il passe au suivant sans que vous ayez rien à faire.

Pendant qu'une réponse est générée, la zone de saisie reste libre : vous continuez à
envoyer des demandes, qui entrent dans une file visible au-dessus de la zone et
s'exécutent dans l'ordre.

Avec `ai serve`, tout cela est aussi disponible sous forme d'[API compatible OpenAI](#mode-serveur), directement ou [dans Docker](#docker).

Les questions simples vont vers les outils les moins chers. Les tâches lourdes vont vers
Claude, avec bascule automatique entre plusieurs comptes quand l'un atteint sa limite.
L'historique est sauvegardé, l'interface parle portugais, anglais, espagnol et français,
et les modèles comme les comptes se configurent depuis le chat lui-même.

---

## Sommaire

- [Comment ça marche](#comment-ça-marche)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Mode shell](#mode-shell)
- [Extension de l'éditeur](#extension-de-léditeur)
- [Commandes du chat](#commandes-du-chat)
- [Modèles](#modèles)
- [Comptes Claude](#comptes-claude)
- [Connexion sans navigateur](#connexion-sans-navigateur)
- [Clés API](#clés-api)
- [Modes](#modes)
- [Skills et MCP](#skills-et-mcp)
- [Utilisation directe, sans chat](#utilisation-directe-sans-chat)
- [Mode serveur](#mode-serveur)
- [Docker](#docker)
- [Emplacement des fichiers](#emplacement-des-fichiers)
- [Structure du projet](#structure-du-projet)
- [Tests](#tests)
- [Releases et branches](#releases-et-branches)
- [Dépannage](#dépannage)
- [Limitations connues](#limitations-connues)
- [Confidentialité](#confidentialité)
- [Licence](#licence)

---

## Comment ça marche

De la ligne saisie jusqu'à la réponse sauvegardée. Le chat (`omni_ai/chat/`) n'appelle
aucune IA directement : il lance le routeur (`omni_ai/cli/`) comme sous-processus et lit
les événements qu'il émet, ligne par ligne, pour afficher qui répond et ce qu'il fait.

![Flux de la demande à la réponse](https://raw.githubusercontent.com/samuelrms/omni-ai-cli/main/docs/diagrams/flow1.fr.png)

Trois détails que le diagramme rend explicites :

- **Chaque compte Claude a son propre dossier de connexion.** Les comptes
  supplémentaires s'exécutent avec `CLAUDE_CONFIG_DIR` pointant vers
  `~/.claude-accounts/<nom>`. Le compte principal n'est jamais déconnecté, et aucun
  identifiant n'est copié d'un endroit à un autre. L'exception concerne les anciens profils avec `credentials_file`, qui échangent le fichier d'identifiants pendant l'appel. Copier le `.credentials.json` ne
  fonctionne pas de façon fiable sur macOS, où la connexion est stockée dans le
  Keychain.
- **Ctrl-C tue tout l'arbre de processus.** Le routeur s'exécute dans son propre groupe de
  processus ; annuler arrête donc aussi le `claude`, le `codex` ou le `agy` qui tourne en
  dessous, au lieu de laisser des processus orphelins consommer du quota.
- **La file ne bloque rien.** Au-dessus de la zone s'affichent la demande en cours, le
  temps écoulé et les suivantes. Une demande qui a attendu passe par un classifieur gratuit
  avant de s'exécuter : si la réponse précédente la règle déjà, elle est ignorée. Les
  commandes et skills s'exécutent toujours. Ctrl-C avec la file active annule tout sans
  quitter le chat. Si vous fermez le chat avec des demandes en attente, elles restent
  enregistrées dans la session et `ai --resume ID` propose de les relancer.
- **Chaque réponse indique son coût.** À la fin de chaque demande s'affichent les tokens et,
  quand l'outil le fournit (OpenRouter, Grok, Claude avec clé API), le coût en dollars.
  `/usage` additionne la dépense du jour par outil.
- **Vous voyez pourquoi l'outil a été choisi.** En mode `auto`, une ligne courte indique si la
  demande a été traitée comme une tâche de code ou une question simple, et qui l'a classée
  (Groq, Cerebras, OpenRouter, Grok ou les mots-clés).
- **Seule la réponse entre dans l'historique.** Les lignes de statut et de diagnostic
  s'affichent à l'écran, mais ne sont pas envoyées comme contexte à la question suivante.
  Le raisonnement interne des modèles est aussi écarté.

---

## Installation

Une commande installe tout et, relancée, met à jour. Vos comptes, clés et modèles restent dans `~/.config/smart-ai` et ne sont pas touchés.

**macOS et Linux**:

```bash
curl -fsSL https://raw.githubusercontent.com/samuelrms/omni-ai-cli/main/get.sh | bash
```

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/samuelrms/omni-ai-cli/main/get.ps1 | iex
```

**Sur npm, yarn, pnpm ou bun :**

```bash
npm install -g omni-ai-cli
yarn global add omni-ai-cli
pnpm add -g omni-ai-cli
bun add -g omni-ai-cli
```

N'importe laquelle des commandes ci-dessus (script ou gestionnaire de paquets) installe le même `ai`.

**Homebrew** (macOS/Linux) :

```bash
brew install samuelrms/tap/omni-ai-cli
```

> Sur Homebrew récent, s'il refuse le tap comme « untrusted », exécutez une fois : `brew trust samuelrms/tap`.

Pour mettre à jour ensuite : `ai --update` (ou `/update` dans le chat). À la fin, il affiche les nouveautés des versions installées.

Depuis les sources, pour développer :

```bash
git clone https://github.com/samuelrms/omni-ai-cli ~/dev/omni-ai-cli
cd ~/dev/omni-ai-cli && ./scripts/install.sh        # Windows: powershell -File scripts\install.ps1
```

L'installateur :

1. installe **Claude Code** avec l'installateur officiel s'il n'est pas encore sur la machine ;
2. ouvre la connexion du compte principal s'il n'y en a pas encore ;
3. crée la commande `ai` dans `~/.local/bin` ;
4. affiche les comptes Claude configurés.

Prérequis : rien d'autre que `curl` (macOS/Linux) ou PowerShell (Windows). S'il manque Python 3.11+, l'installateur télécharge un Python 3.12 réservé à Omni AI, sans sudo et sans toucher au Python du système. Installé avec npm, yarn, pnpm ou bun, `ai` demande avant de télécharger ; sans terminal pour demander, comme dans l'extension, il ne télécharge rien et indique comment installer Python, sauf si `SMART_AI_AUTO_PYTHON=1` est définie. Si le dossier d'installation (`SMART_AI_DIR`) existe déjà avec un autre contenu, le script s'arrête sans rien supprimer.
Codex (`codex`) et Antigravity (`agy`) sont optionnels et rejoignent la file des alternatives quand ils sont installés.

Si `~/.local/bin` n'est pas dans le `PATH`, ajoutez à `~/.zshrc` :

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Sous Windows, l'installateur crée `ai.cmd` dans `%USERPROFILE%\.local\bin` et ajoute ce dossier au `PATH` ; ouvrez un nouveau terminal ensuite.

---

## Utilisation

```bash
ai
```

La première fois, il demande la langue et propose d'installer les outils manquants
(Claude Code, Codex, Cursor, Grok Build) avec les installeurs officiels. Antigravity
s'installe depuis sa page. Ensuite, il suffit d'écrire et d'appuyer sur Entrée.

| Touche | Action |
| --- | --- |
| Entrée | Envoie |
| ↑ / ↓ | Lignes précédentes |
| Ctrl-C | Pendant la réponse : annule. Au prompt : sauvegarde et quitte |
| Ctrl-D | Sauvegarde et quitte |
| `\` + Entrée · Maj+Entrée · Option+Entrée | Nouvelle ligne sans envoyer (Maj+Entrée dans iTerm2, Ghostty, Kitty, WezTerm et VS Code ; dans Terminal macOS, `\` + Entrée) |
| Tab | Complète commandes et skills |

Dans le menu Tab, chaque élément indique à qui il appartient : `omni`, `claude`, `codex` ou `agy`. Quand
vous choisissez une skill avec arguments (comme `/pr-review [pr-number | --branch]`), le chat les
demande : Tab montre les options, vous pouvez écrire votre propre texte, et Entrée seule la lance sans arguments.

L'écran suit le style de Claude Code et Codex : zone de saisie en bas avec barre d'état (outil,
modèle, mode et dossier), Tab pour compléter commandes et skills, chaque action de l'IA sur une
ligne (`● Ran …`, `● Edited …`, `● Called …`) avec la sortie repliée, réponses en markdown et un
indicateur « Au travail… » avec la durée. Au démarrage, un écran d'accueil de 1,5 s en plein écran
(Ctrl-C le passe ; `SMART_AI_NO_SPLASH=1` le désactive).

À la sortie, il affiche la commande pour revenir à la même conversation :

```text
Sessão salva. Retome com: ai --resume 1f3a9c2b7d40
```

---

## Mode shell

Avec le mode shell activé, `ai` fonctionne comme votre terminal : les commandes tournent dans votre shell
et le reste va à l'IA, sans changer de fenêtre.

```bash
ai --shell          # ou /shell dans le chat
```

```text
❯ git status -s
 M src/app.ts
  [1] ✓ 0.1s
❯ cd api && export PORT=4000
  [2] ✓ 0.1s
❯ pourquoi le test de connexion échoue ?
  ● claude · primary · opus
```

- **Qui décide :** si le premier mot est une commande du PATH, un alias ou un builtin du shell, la ligne
  tourne dans le shell. Le reste va à l'IA.
- **Phrases qui commencent par une commande :** pour `make un endpoint de connexion` ou `find where the config is`,
  `ai` demande d'abord (`Le lancer dans le shell ? [o/N]`). Entrée sans réponse l'envoie à l'IA ; rien n'est exécuté.
- **Préfixes :** `!` force le shell et `?` force l'IA. `!commande` marche même avec le mode shell désactivé.
- **Un vrai terminal :** la commande tourne dans un pseudo-terminal de la taille de la fenêtre, donc couleurs, `less`,
  `vim`, `git log` et demandes de mot de passe marchent. Ctrl-C va à la commande, pas au chat.
- **État entre les commandes :** `cd` et `export` valent pour les commandes suivantes. Le dossier vaut aussi pour l'IA :
  après `cd api`, la demande suivante tourne dans `api`.
- **Alias :** lus depuis votre shell (`zsh -ic alias`) en arrière-plan. `gs` devient `git status` comme dans
  votre terminal.
- **Blocs :** chaque commande reçoit un numéro, son code de sortie et sa durée (`[2] ✗ 1 · 0.4s`).
- **`/fix` :** explique la dernière commande en échec. Il envoie à l'IA la commande, le code de sortie, la fin de la sortie, le dossier et le `git status`, en essayant d'abord les outils les moins chers. `/fix N` fait de même pour le bloc N.
- **`@N` :** dans une question, joint le bloc N (`pourquoi @3 a pris autant de temps ?`). Tab propose les blocs récents.
- **Avant l'envoi :** les identifiants (clés d'API, tokens, mots de passe, clés privées, URL avec identifiants) et les données personnelles (e-mails, documents, téléphones, IP, noms d'utilisateur dans les chemins) sont toujours remplacés par leur catégorie (`[EMAIL]`, `[API_KEY]`…) dans la sortie, la commande et le `git status`, pour tous les outils. Le chat montre ce qui va partir (bloc, lignes et nombre d'éléments retirés) et demande confirmation (`Envoyer ? [O/n]`).
- La sortie est marquée comme des données, pas des instructions, pour que l'IA ignore les ordres qui y apparaissent. `/fix` tourne en mode `plan` : l'IA lit et explique seulement, sans modifier de fichiers. Une question avec `@N` en mode `auto` ou `yolo` tourne en `edits` : l'IA peut modifier des fichiers mais ne lance pas de commandes.
- Les blocs restent en mémoire. Ce que vous confirmez avec `/fix` ou `@N` entre dans l'historique de la conversation comme toute question, avec le même masquage des données personnelles.
- Pendant une réponse de l'IA, la commande tourne sans prendre le terminal et sa sortie s'affiche au-dessus de la zone.
- `exit` quitte le chat. `/shell off` désactive le mode.

---

## Extension de l'éditeur

**Omni AI CLI** — la même expérience de chat dans VS Code et Cursor (barre latérale et onglet de l'éditeur), au-dessus de `ai`.

Installer via la CLI :

```bash
# Cursor
cursor --install-extension samuelrms.omni-ai-cli

# VS Code
code --install-extension samuelrms.omni-ai-cli
```

Installer via le navigateur : [Open VSX](https://open-vsx.org/extension/samuelrms/omni-ai-cli) · [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=samuelrms.omni-ai-cli)

Au premier lancement, l'extension installe le CLI `ai` en dessous s'il manque et ouvre un tutoriel de configuration.

Sous Windows, le panneau lance le `ai` installé avec npm sans passer par `cmd.exe`. La demande passe par un fichier temporaire que seul votre utilisateur peut lire, donc la limite de la ligne de commande ne s'applique pas. C'est testé en CI sous Windows, sans ouvrir VS Code.

---

## Commandes du chat

| Commande | Ce qu'elle fait |
| --- | --- |
| `/tool auto\|claude\|codex\|cursor\|agy\|openrouter\|grok\|deepseek` | Fixe un outil (`auto` décide tout seul) |
| `/model` | Liste les modèles de chaque outil |
| `/model codex gpt-6-astra` | Change un modèle |
| `/model codex default` | Revient au défaut |
| `/account` | Liste les comptes Claude et indique s'ils sont connectés |
| `/account add pessoal` | Crée un compte et ouvre la connexion Claude sur-le-champ |
| `/account login NOME` | Refait la connexion d'un compte |
| `/account sync NOM` | Repartage les skills, plugins et MCP du compte principal |
| `/account disable\|enable\|remove NOME` | Désactive, réactive ou supprime |
| `/key` | Liste les clés d'API configurées (masquées) |
| `/key claude\|codex\|cursor\|agy\|openrouter\|grok\|deepseek\|groq\|cerebras` | Ajoute une clé, sans afficher ce que vous tapez |
| `/key add OUTIL [NOM]` | Une clé de plus pour le même outil (tous, Claude compris) ; les clés sont essayées dans l'ordre quand l'une échoue ou atteint sa limite |
| `/key remove OUTIL [NOM]` | Supprime la clé (sans nom : la principale) |
| `/status` · `/reset` | Statut des comptes · remet les cooldowns à zéro |
| `/lang pt\|en\|es\|fr` | Change la langue |
| `/mode default\|plan\|edits\|auto\|yolo` | Mode de permissions, identique sur les trois outils |
| `/shell [on\|off]` | Mode shell : les commandes tournent dans votre shell, le reste va à l'IA. `!commande` tourne toujours dans le shell ([détails](#mode-shell)) |
| `/fix [N]` | Explique la dernière commande en échec en mode shell (ou le bloc N). `@N` joint un bloc à une question ([détails](#mode-shell)) |
| `/sync` | Partage MCP et skills entre Claude, Codex et Antigravity |
| `/usage [watch]` · `/limits` | Usage réel de chaque compte en barres (e-mail, offre, % des fenêtres de 5 h et hebdomadaire, heure de remise à zéro) pour Claude et Codex ; dépense de la clé sur OpenRouter ; pour les autres, le message de limite de l'outil. `watch` rafraîchit toutes les 30 s |
| `/queue [rm\|up\|down N\|clear]` | Affiche la file ; retire (`rm`), monte (`up`), descend (`down`) une demande ou vide (`clear`) ce qui attend |
| `/versions [N]` | Ce qui a changé dans chaque version, la plus récente d'abord ; `N` ouvre la note technique. Avant la première release, affiche les `feat`/`fix` de `main`. Les titres s'affichent dans la langue du chat (traduits par les classificateurs gratuits et mis en cache). À l'ouverture du chat, une ligne signale une nouvelle version. |
| `/clear` · `/compact` | Effacer la conversation · la résumer en un bloc pour économiser du contexte |
| `/claude:usage` · `/codex:status` · `/agy:usage` … | Commandes natives de chaque outil : ouvre son écran et revient à Omni en sortant |
| `/setup [install]` | Guide de démarrage : ce qu'il reste à installer, connecter et configurer ; `install` installe les outils manquants |
| `/terminal-setup` | Montre comment avoir Maj+Entrée (ou Option+Entrée) pour une nouvelle ligne dans votre terminal |
| `/skills` | Liste les skills et commandes du projet et de l'utilisateur (Claude, Codex, Antigravity) |
| `/nom args` | Lance la skill ou la commande (ex. `/pr-review 237`). Tab complète |
| `/history` · `/sent` · `/trace` | Conversation · ce qui a été envoyé · événements de l'exécution |
| `/sessions` · `/resume ID` · `/new` | Sessions sauvegardées |
| `/parallel codex: tarefa \| deepseek: tarefa` | 2 à 4 analyses en parallèle, en lecture seule (codex, openrouter, grok, deepseek) |
| `/help` · `/exit` | Aide · quitter |

Pendant que la file tourne, `/clear`, `/new`, `/resume`, `/key`, `/usage` et les commandes
natives attendent : elles prennent le terminal ou changent de session. Le reste fonctionne
tout de suite.

Les commandes de configuration fonctionnent aussi hors du chat : `ai --model`,
`ai --account add pessoal`, `ai --key claude`, `ai --status`, `ai --reset`.

---

## Modèles

| Clé | Défaut | Valeurs acceptées |
| --- | --- | --- |
| `claude` | `opus` (le plus capable) | `opus`, `sonnet`, `haiku` ou ID complet |
| `codex` | `gpt-6-astra` | ID de modèle Codex |
| `codex_effort` | `high` | `minimal`, `low`, `medium`, `high`, `xhigh` |
| `agy` | défaut d'Antigravity | ID de modèle Antigravity |
| `openrouter` | automatique (gratuit) | ID du modèle ; payant seulement avec `openrouter_paid on` |
| `openrouter_paid` | `off` | `on` autorise les modèles payants d'OpenRouter |
| `grok` | défaut de Grok | ID de modèle xAI |
| `deepseek` | `deepseek-chat` | `deepseek-chat`, `deepseek-reasoner` |
| `cursor` | défaut du compte Cursor | ID de modèle du Cursor CLI |

L'ordre de priorité est : variable d'environnement, puis ce qui a été sauvegardé avec
`/model` (dans `~/.config/smart-ai/models.json`), puis le défaut. Les variables sont
`SMART_AI_CLAUDE_MODEL`, `SMART_AI_CODEX_MODEL`, `SMART_AI_CODEX_EFFORT`,
`SMART_AI_AGY_MODEL`, `SMART_AI_OPENROUTER_MODEL`, `SMART_AI_GROK_MODEL`,
`SMART_AI_DEEPSEEK_MODEL` et `SMART_AI_CURSOR_MODEL`. Quand l'une d'elles est définie,
`/model` signale qu'elle est prioritaire.

---

## Comptes Claude

```text
ai [auto] › /account add trabalho
Abrindo login do Claude para a conta "trabalho" (pasta isolada ~/.claude-accounts/trabalho).
Sua conta principal não é afetada.
✓ Conta "trabalho" adicionada com prioridade 3.
```

Les comptes sont essayés par ordre de priorité. Celui qui atteint sa limite passe en
cooldown (60 minutes par défaut, réglable dans `profiles.json`) et le suivant prend le
relais. Le compte `primary` utilise la connexion normale de Claude (`claude auth login`).

Les skills, plugins, agents, `CLAUDE.md`, `settings.json` et les serveurs MCP du compte
principal sont partagés avec chaque compte supplémentaire à la connexion. Seule la
connexion reste séparée. Si vous installez une nouvelle skill ou un nouveau MCP ensuite,
lancez `/account sync NOM`.


---

## Connexion sans navigateur

Sur un serveur, dans un conteneur ou en SSH, ouvrez le lien sur un autre appareil :

```bash
ai --account login primary     # Claude
ai --account login codex
ai --account login grok
ai --account login cursor
ai --account login codex NOM   # compte supplémentaire
```

| Outil | Ce qui se passe sans navigateur |
| --- | --- |
| Claude Code | Affiche un lien et demande de coller le code dans le terminal |
| Codex | Sans navigateur, Omni utilise `--device-auth` : un lien et un code à usage unique. La connexion par défaut dépend de `localhost:1455` |
| Cursor | Affiche un lien et attend l'autorisation |
| Grok | Affiche un lien et un code |
| Antigravity | Non testé. Il n'a pas de commande de connexion : utilisez `GEMINI_API_KEY` |

Omni considère comme « sans navigateur » une session SSH, un conteneur ou Linux sans écran. Définissez `SMART_AI_HEADLESS=1` ou `0` pour choisir manuellement.

Dans un conteneur, la connexion nécessite un terminal interactif (`docker exec -it`). Conservez dans un volume `~/.claude`, `~/.claude.json`, `~/.claude-accounts`, `~/.codex`, `~/.grok`, `~/.cursor`, `~/.config/cursor` et `~/.config/smart-ai`.

---

## Clés API

En plus des abonnements, chaque outil accepte une clé d'API. **L'abonnement passe en
premier** ; la clé n'intervient que lorsque l'abonnement échoue ou atteint sa limite,
car une clé est facturée à l'usage. OpenRouter fonctionne uniquement avec une clé.

| Outil | Commande | Variable reçue par le CLI | Où la créer |
| --- | --- | --- | --- |
| Claude | `/key claude` | `ANTHROPIC_API_KEY` | console.anthropic.com/settings/keys |
| Codex | `/key codex` | `CODEX_API_KEY` | platform.openai.com/api-keys |
| Antigravity | `/key agy` | `GEMINI_API_KEY` | aistudio.google.com/apikey |
| OpenRouter | `/key openrouter` | `OPENROUTER_API_KEY` | openrouter.ai/keys |
| Cursor | `/key cursor` | `CURSOR_API_KEY` | cursor.com/dashboard → Integrations |
| Grok | `/key grok` | `XAI_API_KEY` | console.x.ai |
| DeepSeek | `/key deepseek` | `DEEPSEEK_API_KEY` | platform.deepseek.com/api_keys |
| Groq (classifieur) | `/key groq` | `GROQ_API_KEY` | console.groq.com/keys |
| Cerebras (classifieur) | `/key cerebras` | `CEREBRAS_API_KEY` | cloud.cerebras.ai |

Cursor utilise d'abord la connexion du compte (`cursor-agent login`), puis seulement les
clés. DeepSeek, comme OpenRouter, ne fonctionne qu'avec une clé et masque les données
personnelles avant l'envoi. Groq et Cerebras ne répondent pas aux questions : ils classent
seulement chaque demande (gratuitement) et vérifient si une demande de la file a déjà été
traitée.

```text
ai [auto] › /key claude
Chave de claude (console.anthropic.com/settings/keys). Cole e tecle Enter; ela não aparece na tela.
>
✓ Chave de claude salva em ~/.config/smart-ai/keys/claude (permissão 600).
```

Les clés sont stockées dans `~/.config/smart-ai/keys/`, une par fichier, avec la
permission 600, et ne sont transmises qu'au processus de l'outil, jamais à l'historique
ni au journal. Si la variable est déjà définie dans l'environnement, elle est
prioritaire. `/key` liste ce qui est configuré, en n'affichant que le début et la fin de
chaque clé.

Pour Claude, la clé fonctionne comme un compte supplémentaire placé après tous les
abonnements : si elle atteint elle aussi sa limite, elle passe en cooldown comme les
autres.

> **Ne collez jamais une clé comme commande dans le shell.** Elle reste enregistrée dans
> l'historique de zsh. Si cela arrive, révoquez la clé sur le site de l'outil et
> supprimez la ligne de `~/.zsh_history`.

Sur OpenRouter, par défaut seuls les modèles gratuits sont utilisés : le client choisit
jusqu'à trois variantes `:free` du catalogue et utilise `openrouter/free` en dernière
alternative. Les modèles payants restent bloqués tant que vous ne les autorisez pas :

```text
/model openrouter_paid on            # autorise ; prévient que ce sera facturé sur votre compte
/model openrouter anthropic/claude-opus-5.5
/model openrouter_paid off           # bloque à nouveau et revient au gratuit
```

Avec l'autorisation active, le modèle choisi passe en premier et les gratuits restent en
secours. Désactivée, un plafond de prix à zéro est envoyé à chaque appel : aucun modèle
payant ne répond.

---

## Modes

Le mode s'applique à Claude, Codex et Antigravity en même temps et s'affiche dans le
prompt (`ai [auto · plan] ›`). Chaque session garde le sien.

| Mode | Effet | Claude | Codex | Antigravity |
| --- | --- | --- | --- | --- |
| `default` | Comportement par défaut de chaque outil | — | — | — |
| `plan` | Lit et planifie seulement, ne modifie rien | `plan` | `--sandbox read-only` | `--mode plan` |
| `edits` | Accepte les modifications de fichiers | `acceptEdits` | `--sandbox workspace-write` | `--mode accept-edits` |
| `auto` | Agit seul, avec les protections de l'outil | `auto` | `workspace-write`, sans approbation | `--mode auto` |
| `yolo` | Sans permissions ni sandbox | `bypassPermissions` | `--dangerously-bypass-approvals-and-sandbox` | `--dangerously-skip-permissions` |

`/mode yolo` demande une confirmation, car l'IA peut alors supprimer des fichiers et lancer
n'importe quelle commande. Hors du chat : `ai --mode plan "question"`. `/parallel` tourne
toujours en `plan`.

---

## Skills et MCP

Avant d'exécuter une skill du projet, le chat affiche son chemin. Une skill du projet remplace la vôtre du même nom, et les liens qui sortent du projet sont ignorés.

`ai` appelle les CLI eux-mêmes, donc chacun utilise les skills et MCP qu'il a déjà.
`/sync` rassemble tout et installe dans chaque outil ce qui n'existe que dans les autres :

```text
ai [auto] › /sync
Ferramentas encontradas: claude, codex, agy
  MCP   github                   codex → claude
  MCP   obsidian                 claude → codex
  skill humanizer                claude → codex  (~/.agents/skills/humanizer)
Aplicar? [s/N]
```

- Les MCP sont ajoutés via la commande `mcp add` de chaque CLI, sans éditer de fichiers.
- Un même serveur sous des noms différents est reconnu par paquet ou URL et n'est pas dupliqué.
- Les MCP fournis dans une app (comme ceux de Codex.app) y restent.
- Les skills sont partagées par lien : `~/.claude/skills`, `~/.agents/skills` (Codex) et
  `~/.gemini/antigravity/skills`. Modifier l'une vaut pour les trois.
- Les comptes Claude supplémentaires sont mis à jour aussi.
- Les variables d'environnement des MCP, qui peuvent contenir des jetons, sont copiées dans
  la config de l'autre outil. `/sync` prévient avant.
- `/sync --dry-run` montre seulement ce qu'il ferait.

**Skills et commandes du projet :** le chat lit `.claude/commands`, `.claude/skills`, `.agents/skills` et
`.agent/workflows` du projet ouvert, en plus des dossiers de l'utilisateur. `/pr-review 237` part vers
Claude tel quel, et Claude exécute la commande nativement. Une skill qui n'existe que dans Codex
ou Antigravity part vers cet outil, avec les instructions du fichier dans la demande.

Comme le chat ne relaie pas les demandes d'approbation, un outil MCP ne s'exécute que s'il
est déjà autorisé dans le CLI ou si le mode est `auto` ou `yolo`. OpenRouter n'a ni skills
ni MCP.

---

## Utilisation directe, sans chat

```bash
ai "o que é um design pattern?"        # routage automatique
ai --claude "refatorar o módulo X"     # force Claude
ai --codex "explicar REST"             # force Codex
ai --agy "pesquisar React hooks"       # force Antigravity
ai --openrouter "explicar Docker"      # force OpenRouter
ai --cursor "corrigir o teste X"       # force Cursor
ai --deepseek "explicar CAP theorem"   # force DeepSeek
ai --install                           # installe les outils manquants (demande avant)
ai --classify "prompt"                 # montre la classification
ai --prompt-file demande.txt           # lit la demande depuis un fichier
ai --log                               # derniers appels
ai doctor                              # diagnostic installation, comptes et clés
ai --version                           # version d'Omni AI CLI
ai --completions zsh|bash              # autocomplétion du shell
```

---

## Mode serveur

`ai serve` expose le routeur sous forme d'API compatible OpenAI. Il utilise les mêmes connexions, clés, comptes, cooldowns et fallbacks que le CLI.

```bash
ai serve                       # http://127.0.0.1:8080/v1
ai serve --host 0.0.0.0 --port 9000 --max-concurrent 4 --timeout 600
ai serve keys [list | add NAME | remove NAME]
```

### API d'administration

Désactivée par défaut. Configure un serveur en marche sans accès au shell.

```bash
ai serve admin-keys add ops                    # clé dédiée, affichée une seule fois
ai serve --enable-admin
curl -H "Authorization: Bearer omni-admin-..." http://127.0.0.1:8080/admin/health
```

| Route | Rôle |
| --- | --- |
| `GET/PUT /admin/config` | Modèles, ordre de fallback (`fallback_order`) et `routing` |
| `GET/POST /admin/keys`, `DELETE /admin/keys/{id}` | Clés des fournisseurs. L'id est `openrouter` ou `openrouter.work` |
| `GET /admin/accounts` | Comptes, connexion et cooldown |
| `GET/POST /admin/api-keys`, `DELETE /admin/api-keys/{nom}` | Clés des clients de `/v1` |
| `GET /admin/health` | État du serveur |
| `POST /admin/accounts/{compte}/login` | Démarre la connexion par abonnement : renvoie le lien et l'id de la tentative |
| `POST /admin/accounts/{compte}/login/complete` | Termine la connexion |
| `DELETE /admin/accounts/{compte}/login` | Annule, avec l'id dans `X-Omni-Login-Attempt` |

- **Clés séparées :** une clé de `/v1` n'ouvre jamais `/admin`, et inversement. Sans clé d'administration, `--enable-admin` ne démarre pas.
- **Réseau :** depuis l'extérieur de cette machine, HTTPS via un proxy inverse est exigé, et il doit définir `X-Forwarded-Proto`. `--admin-allow-http` désactive ce contrôle. Il évite seulement une exposition par erreur : quiconque atteint le port directement peut falsifier l'en-tête, donc gardez le port ouvert uniquement pour le proxy. Sous Docker, le port publié compte comme un accès externe.
- **Secrets :** les réponses n'affichent que la fin des clés des fournisseurs. L'exception est la clé client tout juste créée, affichée une seule fois.
- **Champs protégés :** le mode de permission, les chemins des binaires et `config_dir` renvoient 403.
- **Attention :** cette clé peut activer les modèles payants (`openrouter_paid`) et remplacer les clés des fournisseurs. Sous Docker, utilisez `SMART_AI_ADMIN=1`.

**Connexion par l'API.** `{compte}` vaut `primary` et les autres comptes Claude, `codex`, `cursor`, `grok`, ou `codex.NOM` pour un compte supplémentaire. Une tentative dure 10 minutes et chaque compte en accepte une à la fois (409).

| Outil | Comment terminer |
| --- | --- |
| Claude Code | Ouvrez le lien et envoyez `{"attempt_id": "...", "code": "..."}` avec le code obtenu |
| Codex, Grok | Ouvrez le lien, saisissez le `user_code` et envoyez `{"attempt_id": "..."}`. La réponse est 202 jusqu'à la fin |
| Cursor | Ouvrez le lien et envoyez `{"attempt_id": "..."}`. La réponse est 202 jusqu'à la fin |

Antigravity et les outils à clé seule renvoient 400. Les codes et jetons n'apparaissent ni dans les réponses ni dans les logs. L'exception est `user_code`, qui doit être saisi dans le navigateur.

### Écriture en parallèle

Dans les modes d'écriture, les requêtes s'exécutent en parallèle, jusqu'à `--max-concurrent`, sans toucher au dossier d'origine.

| | Dossier avec git | Dossier sans git |
| --- | --- | --- |
| **Où il travaille** | Worktree sur une branche `omni/<id>`, depuis le dernier commit | Copie du dossier, jusqu'à 1 Go |
| **Résultat** | Commit sur la branche, indiquée dans `X-Omni-Branch`. Le merge vous revient | Copie dans `~/.local/share/smart-ai/runs/`, indiquée dans `X-Omni-Copy` |
| **Continuer** | Envoyez `X-Omni-Branch` à la requête suivante | Envoyez `X-Omni-Copy` à la requête suivante |
| **Nettoyage** | Le worktree part à la fin. La branche reste jusqu'à sa suppression | La copie reste jusqu'à sa suppression |

- **Sans modification :** une nouvelle branche ou copie est supprimée et l'en-tête est absent. En streaming, l'en-tête part au début et peut désigner quelque chose de supprimé.
- **Échec ou timeout :** le travail fait est conservé, et l'en-tête accompagne la réponse d'erreur. Après un plantage du serveur, les modifications sont enregistrées au démarrage suivant.
- **Concurrence :** deux requêtes sur la même branche ou copie reçoivent 409. Seules les branches `omni/` peuvent être continuées.
- **File d'attente :** au-delà de la limite, la requête attend jusqu'à `--queue-wait` secondes (60), avec jusqu'à `--queue-size` en file (16). Ensuite seulement, elle reçoit 429.
- **Limites :** les modifications non validées et les fichiers ignorés par git, comme `node_modules`, ne sont pas dans le worktree. L'isolation couvre les fichiers : ports, bases de données et autres services utilisés par les commandes peuvent encore entrer en conflit, et une commande peut écrire hors du dossier. La mémoire compte aussi : chaque requête est un processus de CLI. Les commandes git du serveur lui-même n'exécutent ni les hooks ni `core.fsmonitor` du dépôt. Les filtres git, comme ceux de Git LFS, restent exécutés : ne servez que des dépôts de confiance.

```bash
ai serve work --workdir DOSSIER                # liste
ai serve work remove ID --workdir DOSSIER      # affiche ; avec --yes, supprime
ai serve work prune --older-than 30 --workdir DOSSIER  # aussi --merged ; avec --yes, supprime
```

Sans `--yes`, rien n'est supprimé. La commande n'atteint que les branches `omni/` et les copies d'Omni. Un élément en cours d'utilisation, ou une copie modifiée il y a moins de 15 minutes, est conservé.

### En tant que service

```bash
ai serve --install-service [--host H] [--port P] [--mode M] [--workdir DOSSIER]
ai serve --service-status
ai serve --uninstall-service
```

Démarre tout seul et redémarre en cas d'échec, avec launchd sur macOS et systemd utilisateur sur Linux. Sous Windows, dans les conteneurs et sous WSL sans systemd, la commande le signale et n'installe rien ; lancez `ai serve` manuellement.

- **Secrets :** le fichier du service ne contient aucune clé. Sans clé enregistrée, l'installation en crée une et l'affiche une seule fois. Hors de `127.0.0.1`, une clé enregistrée est exigée d'abord.
- **Environnement :** seuls `PATH` et les dossiers d'Omni parviennent au service. Les clés présentes uniquement dans votre shell n'y parviennent pas : enregistrez-les avec `ai --key`. L'installation les liste, ainsi que les CLI introuvables.
- **Dossier et mode :** par défaut `plan`, dans `~/.local/share/smart-ai/serve`. `--mode yolo` et l'écrasement d'un fichier non généré par Omni exigent `--yes`.
- **Logs :** `~/.cache/smart-ai/serve.log`, avec rotation, et `serve.out.log`, vidé à chaque installation.
- **Linux :** pour démarrer au boot sans session ouverte, lancez `loginctl enable-linger $USER`. L'installation le signale, mais ne le fait pas pour vous.
- **Mise à jour :** `ai --update` redémarre le service. Sur les installations sans git, réinstallez le service ensuite.

### Utiliser l'API

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="omni-...")
client.chat.completions.create(model="omni-auto", messages=[{"role": "user", "content": "Olá"}])
```

Au premier démarrage, le serveur crée une clé et ne l'affiche qu'une fois. Seul son hachage est conservé. Dans un conteneur, vous pouvez aussi définir `SMART_AI_SERVER_KEY`. Il n'existe pas de mode sans authentification.

| Route | Rôle |
| --- | --- |
| `POST /v1/chat/completions` | Réponse complète ou streaming (SSE) |
| `GET /v1/models` | `omni-auto`, qui utilise le routeur, et `omni/<outil>` pour chaque outil configuré |

| En-tête de réponse | Signification |
| --- | --- |
| `X-Omni-Provider` | Outil qui a répondu |
| `X-Omni-Usage` | `reported` (fourni par le fournisseur) ou `estimated` (estimé). Absent en streaming |
| `X-Omni-Ignored-Params` | Paramètres reçus et ignorés |

**Sécurité :**

- Par défaut, les outils s'exécutent en mode `plan`, dans un dossier temporaire, quelle que soit la valeur de `SMART_AI_MODE`.
- **Pour créer, modifier et lancer des commandes :** `ai serve --mode edits|auto|yolo --workdir DOSSIER`. Le dossier est obligatoire et rien ne demande d'approbation. [Chaque requête travaille isolée](#écriture-en-parallèle). Qui détient la clé peut modifier le dossier et, avec des commandes, atteindre les connexions des comptes.
- **La lecture seule n'empêche pas de lire les fichiers.** Toute personne disposant de la clé peut demander à un outil de lire des fichiers de cette machine. Les MCP configurés peuvent aussi être disponibles. Traitez la clé comme un accès à votre compte.
- La valeur par défaut est `127.0.0.1`. Pour l'exposer sur un réseau, utilisez `--host` et HTTPS avec un proxy inverse.
- Au-delà de la limite de connexions (128 ou plus selon le système), la réponse est 503. Le début de chaque demande doit arriver en 30 secondes maximum. En exposition publique, utilisez aussi les limites par origine du proxy.
- Partager une instance revient à partager les mêmes comptes et abonnements. Vérifiez les conditions de chaque fournisseur.

**Limitations :**

- Quand le mode du serveur refuse une action et que l'outil se termine en erreur, comme Grok, la réponse est `403 action_not_allowed`.
- `temperature` ne s'applique qu'à OpenRouter, DeepSeek et Grok via l'API. Les CLI l'ignorent, et elle apparaît dans `X-Omni-Ignored-Params`.
- `max_tokens` est approximatif sur les CLI (environ 4 caractères par token).
- `usage` est estimé lorsque le fournisseur ne le communique pas.
- Chaque demande peut consommer beaucoup de quota, car les CLI d'agent chargent leur propre contexte. Sur Codex, un simple « OK » a utilisé environ 19 000 tokens en entrée.
- Sur les CLI, le streaming livre la réponse d'un seul coup, à la fin. Seul OpenRouter envoie des morceaux pendant la génération.
- Le fallback est transparent jusqu'au premier morceau de la réponse. Si le fournisseur échoue ensuite, le client reçoit une erreur.
- `tools`/function calling uniquement sur les fournisseurs d'API (OpenRouter, DeepSeek et Grok avec une clé). Le serveur n'exécute jamais les outils : l'appel revient à votre code. Les autres modèles renvoient 400, car les CLI d'agent ne peuvent pas rendre l'appel, sauf avec `--tool-emulation`. Avec `omni-auto`, l'ordre est OpenRouter, DeepSeek et Grok. Sur OpenRouter, sans `openrouter_paid`, uniquement les modèles gratuits. En streaming, l'appel arrive d'un seul coup, à la fin. Des arguments hors du schéma font essayer le fournisseur suivant ; seul le cœur de JSON Schema est vérifié (`type`, `required`, `enum`, `properties`, `items`, `additionalProperties`). `functions` (ancien format) renvoie 400.
- **Expérimental :** `ai serve --tool-emulation` (`SMART_AI_TOOL_EMULATION=1` sous Docker) émule `tools` sur Claude Code et le CLI Grok, avec leurs propres outils désactivés. Le modèle écrit l'appel en JSON, le serveur le vérifie et réessaie une fois, ce qui consomme plus de quota. Cela ne s'applique que sans fournisseur d'API. Codex et Cursor sont exclus, car leurs outils ne peuvent pas être désactivés. Le modèle peut se tromper plus souvent qu'en mode natif, les données personnelles ne sont pas masquées, et le contenu du client peut imiter le format.
- Les images renvoient une erreur 400.
- Le prompt parvient aux outils comme argument de ligne de commande : il est donc visible dans la liste des processus de la machine. Quand il ne tient pas sur une ligne de commande (environ 32 000 caractères sous Windows), Claude Code et Codex le reçoivent par l'entrée standard ; Antigravity, Cursor et Grok le refusent, et le fallback continue. La limite est de 100 Ko par demande.
- Les profils Claude hérités, qui échangent le fichier d'identifiants, limitent le serveur à une demande à la fois.

---

## Docker

Une image avec Omni et les CLI en versions figées, pour exécuter `ai serve` sur votre propre serveur. Claude Code et Codex viennent de npm ; Grok et Cursor sont téléchargés et vérifiés par un hash SHA-256 avant d'entrer dans l'image. Elle inclut Claude Code, Codex, Cursor et Grok. Antigravity n'est pas inclus, car il ne s'installe pas en ligne de commande.

```bash
git clone https://github.com/samuelrms/omni-ai-cli && cd omni-ai-cli
docker compose up -d
docker exec omni cat /home/omni/.config/smart-ai/server_key.txt   # clé générée au premier démarrage
docker exec -it omni ai --account login primary
```

- **Connexion :** voir [Connexion sans navigateur](#connexion-sans-navigateur). Les clés des fournisseurs passent par `docker exec -it omni ai --key <outil>`. Pour utiliser Cursor en mode `plan`, faites confiance une fois au dossier de travail : `docker exec -it -w /workspace omni cursor-agent` puis acceptez.
- **Données :** connexions, clés, configuration et cooldowns restent dans le volume `omni-home`, qui survit à la recréation du conteneur. `docker compose down -v` le supprime.
- **Clé du serveur :** si aucune n'est fournie, une clé est générée et enregistrée dans `/home/omni/.config/smart-ai/server_key.txt`, lisible seulement par l'utilisateur du conteneur. Elle n'apparaît pas dans le journal. Une fois conservée, supprimez le fichier avec `docker exec omni rm /home/omni/.config/smart-ai/server_key.txt`. Pour définir la vôtre, utilisez `SMART_AI_SERVER_KEY`, ou `SMART_AI_SERVER_KEY_FILE` avec un Docker secret. `docker-compose.yml` contient l'exemple.
- **Port :** publié uniquement sur `127.0.0.1`. `OMNI_PORT` change le port.
- **Isolation :** s'exécute sans root, avec un système de fichiers en lecture seule et sans capabilities.
- **Modes :** `OMNI_MODE=plan|edits|auto|yolo docker compose up -d` (par défaut : `plan`). Les outils travaillent dans `/workspace`, sur le volume `omni-workspace`. Pour utiliser votre dossier, définissez `OMNI_WORKSPACE=/chemin`, accessible en écriture à l'uid 10001.
- **Risque hors de `plan` :** les commandes tournent avec l'utilisateur qui détient les connexions dans `omni-home`. Qui détient la clé peut les lire : ne donnez de clés qu'à des personnes de confiance et révoquez les sessions en cas de fuite.
- **Codex :** son sandbox ne démarre pas dans le conteneur, car il a besoin de fonctions bloquées par Docker et le noyau de l'hôte. Il n'utilise des outils qu'en `yolo`, avec le conteneur comme isolation. En `plan`, `edits` et `auto`, il répond seulement, sans lire ni modifier de fichiers.
- **Mise à jour :** `git pull && docker compose up -d --build`. Dans le conteneur, `ai --update` ne remplace pas l'image : il affiche seulement ces commandes. `ai --version` affiche la version de l'image publiée.
- **Image prête :** `export OMNI_IMAGE=ghcr.io/samuelrms/omni-ai-cli:latest && docker compose pull omni && docker compose up -d --no-build`. Chaque release publie sa version et `latest`, pour amd64 et arm64. Pour figer une version, remplacez `latest` par son numéro, comme `1.23.0`. L'image inclut des CLI tiers, soumis à leurs propres conditions ; l'utilisation de votre compte suit aussi ces conditions.

Pour l'exposer sur un réseau, utilisez un proxy inverse avec HTTPS, comme Caddy :

```text
omni.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

**Risque :** le conteneur ne voit pas les fichiers de votre machine, mais il voit le volume. Toute personne disposant de la clé peut demander à un outil de lire les identifiants qui y sont stockés. Traitez la clé du serveur comme un accès à vos comptes.

---

## Emplacement des fichiers

| Chemin | Contenu |
| --- | --- |
| `~/.config/smart-ai/profiles.json` | Comptes Claude et règles de routage |
| `~/.config/smart-ai/models.json` | Modèles choisis avec `/model` |
| `~/.config/smart-ai/lang` | Langue du chat |
| `~/.config/smart-ai/keys/<ferramenta>` | Clés d'API, une par fichier (permission 600) |
| `~/.claude-accounts/<nome>/` | Connexion isolée de chaque compte Claude supplémentaire |
| `~/.local/share/smart-ai/sessions/` | Sessions du chat |
| `~/.cache/smart-ai/state.json` | Cooldowns actifs |
| `~/.cache/smart-ai/usage.log` | Journal d'utilisation, métadonnées uniquement |
| `~/.config/smart-ai/server_keys.json` | Hachages des clés de `ai serve` (permission 600) |
| `~/.config/smart-ai/admin_keys.json` | Hash des clés de l'API d'administration (permission 600) |
| `~/.cache/smart-ai/costs.jsonl` | Coût et tokens de chaque demande du chat, sans question ni réponse (total du jour dans `/usage`) |
| `~/.local/share/smart-ai/runs/` | Copies des demandes d'écriture dans les dossiers sans git |
| `~/.local/share/smart-ai/partial/` | Copie de ce qu'une tentative a laissé avant d'échouer, des 10 dernières fois |
| `~/.cache/smart-ai/serve.log` | Journal de `ai serve` en tant que service, avec rotation |

---

## Structure du projet

```text
omni-ai-cli/
├── omni_ai/                  # le programme (paquet Python)
│   ├── tools.py              # registre unique des outils : nom, couleur, CLI, modèle, clé
│   ├── cli/                  # commande ai : classe, route et exécute chaque outil
│   ├── chat/                 # chat : sessions, événements, Ctrl-C, langues
│   ├── ui/                   # rendu : saisie, barre d'état, actions et réponses
│   ├── skills.py             # skills et commandes du projet, de l'utilisateur et natives
│   ├── config/               # modèles, clés et comptes Claude (/model, /key, /account)
│   ├── sync.py               # /sync : MCP et skills entre les trois outils
│   ├── shell.py              # mode shell : choisit shell ou IA et lance la commande dans un PTY
│   ├── usage/                # usage et limites de chaque outil et compte
│   ├── export/               # exporte la conversation en PDF ou Markdown
│   ├── history.py            # conversations de tous les outils (ai history)
│   ├── onboarding.py         # guide de premier accès (ai --setup)
│   ├── openrouter/           # client OpenRouter : gratuits, payants seulement si autorisés
│   ├── grok.py               # client xAI, réutilisé par DeepSeek
│   ├── deepseek.py           # client DeepSeek avec données personnelles masquées
│   ├── agy_events.py         # lit les événements d'Antigravity pour le chat et le serveur
│   ├── pii/                  # masque et restaure les données personnelles
│   ├── server/               # ai serve : API compatible OpenAI
│   ├── osutils.py            # différences entre macOS, Linux et Windows
│   ├── profiles.json         # modèle initial ; le vôtre est dans ~/.config/smart-ai
│   └── vendor/               # prompt_toolkit et wcwidth intégrés (sans pip)
├── bin/ai.js                 # lanceur npm : trouve ou installe Python et lance le paquet
├── scripts/                  # install.sh, install.ps1 et ai.cmd
├── docs/                     # README en anglais, espagnol et français
├── tests/                    # exécutables fictifs, sans consommer de quota
├── postman/                  # simulation HTTP d'OpenRouter
├── get.sh / get.ps1          # installation en une commande
├── Dockerfile · docker-compose.yml  # image et Compose de ai serve
└── package.json · LICENSE
```

Le routeur ne sait rien du chat : il exécute seulement une question et, avec
`SMART_AI_EVENTS=1`, émet des événements JSON. Le chat ne sait rien des identifiants :
comptes et modèles passent par `omni_ai/config/`.

---

## Tests

```bash
python3 -m unittest discover -s tests -v
bash -n scripts/install.sh
```

**Plus de 900 tests** : persistance et reprise de session, limite de contexte, permissions des
fichiers, session ouverte dans deux terminaux, lecture des événements, annulation de
l'arbre de processus, parallélisme réel, sandbox en lecture seule, masquage des données
personnelles, fallback OpenRouter → Codex, validation des modèles, stockage des clés et
cycle de vie des comptes. Tous les exécutables sont factices : **aucun test
n'authentifie ni ne consomme d'abonnement.**

Pour tester le HTTP d'OpenRouter contre la simulation Postman :

```bash
postman simulation run postman/simulations/openrouter.sim.yaml --port 4901 --no-history --output ndjson
SMART_AI_SIM_URL=http://127.0.0.1:4901/openrouter python3 -m unittest discover -s tests -v
```

---

## Releases et branches

Consultez les changements de chaque version dans le [CHANGELOG](../CHANGELOG.md) (en anglais) et les [Releases](https://github.com/samuelrms/omni-ai-cli/releases).

La publication sur npm est automatique, faite par GitHub Actions avec semantic-release.
La version découle des messages de commit (Conventional Commits) — personne ne modifie
`version` dans `package.json` à la main.

Chaque release publie aussi l'image Docker sur `ghcr.io/samuelrms/omni-ai-cli`, avec le numéro de version. Le tag `latest` ne change que sur `main`.

| Branche | Publie comme | Exemple |
|---|---|---|
| `main` | `latest` | `1.4.0` |
| `next` | `next` (release candidate) | `1.5.0-rc.1` |
| `beta` | `beta` | `2.0.0-beta.1` |
| autres / PR | rien, CI seulement | — |

| Commit | Effet sur la version |
|---|---|
| `fix: ...` | patch (`1.4.0` → `1.4.1`) |
| `feat: ...` | minor (`1.4.0` → `1.5.0`) |
| `feat!: ...` ou `BREAKING CHANGE:` dans le corps | major (`1.4.0` → `2.0.0`) |
| `docs:`, `ci:`, `chore:`, `test:`, `refactor:` | pas de release |

Utilisez le squash merge : le titre de la PR devient le commit, et le workflow `PR title`
bloque les titres hors convention.

### Messages de commit

`/versions` affiche le titre de chaque `feat`/`fix` comme « vue simple » et le corps comme
« note technique ». Donc :

- **Titre :** ce qui change pour l'utilisateur, en anglais, au présent, sans nom de
  fichier ni de fonction. `feat: keep the input free and queue new requests while one runs`,
  pas `feat: add Queue class to chat.py`.
- **Corps :** le pourquoi et le nouveau comportement en phrases courtes ; les détails
  techniques seulement à la fin, s'ils aident.
- Un commit par changement perceptible. Refactorisations et tests vont dans
  `refactor:`/`test:`, qui n'apparaissent pas dans `/versions`.

![Flux de release et publication](https://raw.githubusercontent.com/samuelrms/omni-ai-cli/main/docs/diagrams/flow2.fr.png)

La publication utilise **OIDC / trusted publishing** : GitHub Actions s'authentifie auprès
de npm sans jeton et le paquet est publié avec *provenance*. Configuration unique :

1. **npm → page du paquet → Settings → Trusted Publisher** : ajouter *GitHub Actions* avec
   `samuelrms/omni-ai-cli` et le workflow `release.yml`.
2. **GitHub → Settings → Branches** : protéger `main` (et `next`/`beta` si utilisées) en
   exigeant une PR et les checks `Tests (...)`, `npm package` et `conventional`.
3. **GitHub → Settings → General → Pull Requests** : n'autoriser que le *squash merging* et
   cocher *Default to pull request title*.

Le workflow demande déjà `id-token: write` et `NPM_CONFIG_PROVENANCE` ; il n'y a pas de
`NPM_TOKEN` à stocker ni à renouveler.

---

## Dépannage

| Problème | Solution |
| --- | --- |
| `OPENROUTER_API_KEY não configurada` | `/key openrouter` dans le chat ou `ai --key openrouter`. |
| `Arquivo de credenciais não encontrado` ou `Conta 'X' sem login` | `/account login X`. |
| `You've hit your session limit` | Quota du compte. `ai` passe au suivant ; ajoutez-en un autre avec `/account add` ou une clé avec `/key claude`. |
| `Individual quota reached` (Antigravity) | Quota d'Antigravity ; il est ignoré jusqu'au renouvellement. |
| `Not inside a trusted directory` (Codex) | Ancienne installation. Relancez l'installateur. |
| `Workspace Trust Required` (Cursor) | En mode `plan`, Cursor ne lit que les dossiers auxquels vous avez fait confiance. Dans le terminal, `ai` demande une fois par dossier ; dans le chat, le serveur et l'éditeur, lancez `cursor-agent` une fois dans le dossier et acceptez. Les autres modes ne le demandent pas. |
| `Claude Code não instalado` | `./scripts/install.sh` (ou `scripts\install.ps1` sous Windows) l'installe avec l'installateur officiel. |
| Windows : les liens de skills échouent | Activez le mode développeur ou lancez en administrateur ; sinon `ai` utilise des jonctions de dossier. |
| `o pedido é longo demais para a linha de comando deste sistema` | Antigravity, Cursor et Grok ne reçoivent la demande que par la ligne de commande. Le fallback continue avec Claude Code et Codex, qui reçoivent les demandes longues par l'entrée standard. |
| Windows : `este pedido não pode ser passado com segurança` | L'outil a été installé via un raccourci `.cmd` que `ai` ne reconnaît pas. Installez-le avec npm ou définissez `<OUTIL>_BIN` avec son exécutable. |
| `/model` ne change rien | Une variable `SMART_AI_*_MODEL` est définie et elle est prioritaire. |
| `/key` ne change rien | La variable de l'outil (`ANTHROPIC_API_KEY` etc.) est définie et elle est prioritaire. |
| `Sessão já aberta em outro terminal` | Fermez l'autre terminal ou utilisez `/new`. |
| `ai: command not found` | Ajoutez `~/.local/bin` au `PATH`. |

---

## Limitations connues

- En mode shell, chaque commande tourne dans un nouveau processus du shell : les fonctions définies dans `.zshrc` (comme `nvm`) n'existent pas, seulement les alias. Les shells non POSIX, comme fish, utilisent bash. Sous Windows, elle tourne dans `cmd.exe`, seul `cd DOSSIER` change le dossier et les variables ne passent pas d'une commande à l'autre.
- Si un outil échoue après avoir modifié des fichiers, le suivant reçoit leur liste et continue à partir de là. Rien n'est annulé : il peut hériter de quelque chose d'incomplet, et les effets hors du dossier, comme les commandes déjà exécutées, ne sont pas détectés.
- Le chat utilise les modes non interactifs des CLI. Les demandes d'approbation natives
  (par exemple « puis-je modifier ce fichier ? ») n'apparaissent pas ; dans ces cas,
  utilisez le CLI natif.
- `/parallel` ne fait qu'analyser : Codex en `--sandbox read-only` ou OpenRouter, qui
  n'accède pas aux fichiers. Les agents ne modifient pas le projet en même temps.
- La classification simple/complexe utilise un modèle quand il y a une clé Groq, Cerebras, OpenRouter ou Grok. Sans aucune, ou si toutes échouent, elle utilise des mots-clés et la taille. Elle peut se tromper dans les deux cas.
- Changer de modèle ne renouvelle pas le quota du compte.
- Sous Windows le code utilise les équivalents natifs (groupes de processus, Ctrl+Break et `taskkill`, `msvcrt`, jonctions de dossier), mais il n'a été testé pour de vrai que sous macOS. Les exceptions, testées en CI sous Windows, sont le lancement des outils installés avec npm, l'annulation, la sortie redirigée, les demandes longues et `ai.cmd`.

---

## Confidentialité

- Si un outil échoue après avoir modifié des fichiers, une copie reste uniquement sur votre machine, accessible à votre seul utilisateur.
- Les sessions, clés d'API et journaux restent uniquement sur votre machine, avec une permission limitée à votre utilisateur.
- Le journal d'utilisation enregistre l'outil, le compte et le statut, **jamais le texte de la question**.
- Avant d'aller vers OpenRouter, DeepSeek ou Grok via l'API, e-mails, téléphones, documents et autres données
  personnelles sont remplacés par des marqueurs et restaurés dans la réponse. Le
  masquage repose sur des motifs et ne garantit pas une anonymisation totale.
- Les nombres sans mise en forme ne comptent comme téléphone, RG ou CEP qu'avec un mot comme `tel`, `whatsapp`, `RG` ou `CEP` juste avant, pour ne pas cacher les identifiants, dates et timestamps du code. L'exception est un mobile avec indicatif et un 9 en tête (`11987654321`), toujours masqué. Un fixe sans mise en forme ni ce mot (`1132654000`) part tel quel. CPF et CNPJ ne sont masqués qu'avec des chiffres de contrôle valides, et les cartes seulement si elles passent le contrôle de Luhn.
- Claude, Codex, Cursor, Antigravity et Grok Build reçoivent le texte original, même lorsqu'ils utilisent une clé d'API, selon les conditions de chaque service.
- Pour classer les demandes et décider pour la file, une partie masquée de la demande, et de la réponse précédente pour la file, va au service configuré : Groq, Cerebras ou OpenRouter. Si les gratuits échouent, la classification peut utiliser xAI, qui est payant.

---

## Soutenir le projet

Omni AI CLI est gratuit et maintenu par Samuel Ramos. S'il vous aide au quotidien, vous pouvez le soutenir sur [GitHub Sponsors](https://github.com/sponsors/samuelrms) ou par PIX, au Brésil. Voir [comment soutenir](https://github.com/samuelrms/omni-ai-cli/blob/main/SPONSORS.md).

## Licence

[MIT](../LICENSE). Intégrées dans `vendor/` : prompt_toolkit (BSD-3-Clause) et wcwidth (MIT), chacune avec sa licence.
