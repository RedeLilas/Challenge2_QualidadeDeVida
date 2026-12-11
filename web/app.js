// Controlador principal da interface Rede Lilás:
// - Navegação lateral entre seções (Início, Perfil & Triagem, Benefícios, Direitos, Locais DF e Fonar)
// - Bloqueio amigável dos blocos personalizados até que o perfil esteja respondido (com redirecionamento automático)
// - Botões "Apagar meus dados" e "Saída rápida" em todas as páginas
// - Chat flutuante sempre acessível com detecção imediata de risco (190) e consulta jurídica (/juridico)
"use strict";

// Site neutro da saída rápida. location.replace() tira esta página do histórico.
const SITE_NEUTRO = "https://www.climatempo.com.br/previsao-do-tempo/cidade/61/brasilia-df";
// Rota do orquestrador de agentes (s4-orquestrador-agentes): classifica e responde no mesmo pedido.
const ROTA = "/orquestrar";
const ROTA_REDE = "/rede-protecao";
// Faixas de CEP do DF (s4-rede-atendimento). O CEP da usuária é conferido só no aparelho, com web/rede.js.
const ROTA_CEP = "/cep-ra";
const REGRAS_DE_RISCO = "/regras/risco_imediato.json";
const REGRAS_DE_BENEFICIOS = "/regras/beneficios.json";
const REGRAS_DE_TRIAGEM = "/regras/triagem_fonar.json";
// Um pouco acima do LLM_TIMEOUT do servidor (padrão 30 s): o servidor desiste primeiro e
// devolve a mensagem com o Ligue 180. Este limite só vale quando a conexão cai.
const TEMPO_LIMITE_MS = 35000;

const TEXTOS = {
  semInternet: "Sem internet. Sua mensagem não foi enviada ao servidor, mas veja abaixo uma orientação local.",
  falha: "Não consegui responder agora. Tente de novo em alguns instantes. Se precisar falar com alguém, ligue 180 (gratuito, 24 horas).",
  demorou: "A resposta está demorando. Tente de novo em alguns instantes.",
  pensando: "Escrevendo resposta…",
  transcrevendo: "Transcrevendo o áudio…",
  cepForaDoDF:
    "Esse CEP não é do Distrito Federal. Os serviços que eu mostro são só do DF. Para orientação em qualquer lugar do Brasil, ligue 180 (gratuito, 24 horas).",
};

// Ícones SVG limpos usados nos botões, menu lateral e cartões
const ICONES = {
  home: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5.5v-6h-5v6H4a1 1 0 0 1-1-1v-9.5Z"/></svg>',
  check: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 4.5 4.5L19 7"/></svg>',
  benefit: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="13" rx="2.5"/><path d="M12 9.5v6M9.5 11.5h3.5a1.5 1.5 0 0 1 0 3h-2a1.5 1.5 0 0 0 0 3H14"/></svg>',
  scale: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18M5 7h14M5 7l-3 6h6l-3-6Zm14 0-3 6h6l-3-6ZM8 21h8"/></svg>',
  pin: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-5.6-7-11a7 7 0 1 1 14 0c0 5.4-7 11-7 11Z"/><circle cx="12" cy="10" r="2.5"/></svg>',
  shield: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v6c0 5 3.4 7.9 7 9 3.6-1.1 7-4 7-9V6l-7-3Z"/></svg>',
  lock: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
  trash: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2m-9 0 1 14h8l1-14"/></svg>',
  phone: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2A19.8 19.8 0 0 1 3.1 5.2 2 2 0 0 1 5.1 3h3a2 2 0 0 1 2 1.7l.7 3.3a2 2 0 0 1-.6 1.8l-1.5 1.5a16 16 0 0 0 6 6l1.5-1.5a2 2 0 0 1 1.8-.6l3.3.7a2 2 0 0 1 1.7 2Z"/></svg>',
  alert: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 9v4m0 4h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>',
  exit: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4m7 14 5-5-5-5m5 5H9"/></svg>',
  arrow: '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>',
  back: '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5m6-6-6 6 6 6"/></svg>',
  spark: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z"/></svg>',
  chat: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.7 8.7 0 0 1-4-.9L3 20l1.3-4.2A8.3 8.3 0 0 1 3 11.5 8.5 8.5 0 0 1 11.5 3h1A8.5 8.5 0 0 1 21 11.5Z"/></svg>',
  close: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg>',
  menu: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  chevron: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
  mic: '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
  stop: '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>',
  info: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 16v-4m0-4h.01"/></svg>',
};

// Os ícones são decorativos: o texto ou o aria-label do botão já dizem o que ele faz.
// Sem aria-hidden, o leitor de tela anuncia "imagem" sem nome.
for (const nome of Object.keys(ICONES)) {
  ICONES[nome] = ICONES[nome].replace("<svg ", '<svg aria-hidden="true" focusable="false" ');
}

function aplicarIcones(raiz = document) {
  raiz.querySelectorAll("[data-icon]").forEach((el) => {
    const nome = el.getAttribute("data-icon");
    if (ICONES[nome]) el.innerHTML = ICONES[nome];
  });
}

// =========================================================================
// ESTADO DA APLICAÇÃO
// =========================================================================
let secaoAtual = "home";
let destinoAposPerfil = "benefits";
let etapaAtualWizard = 0;
let direcaoWizard = "slide-in";
let perfilUsuario = typeof Perfil !== "undefined" ? Perfil.ler() : {};

// #195: se o navegador não deixa guardar o perfil, o formulário avisa em vez de perder as respostas em silêncio.
const avisoSemSalvar = document.getElementById("aviso-sem-salvar");
if (avisoSemSalvar && typeof Perfil !== "undefined" && typeof Perfil.podeSalvar === "function") {
  avisoSemSalvar.hidden = Perfil.podeSalvar();
}
let servicosRedeDF = [];
let faixasCepDF = [];
let respostasFonar = {};
let ordemRespostasFonar = [];
let regrasDeBeneficios = null;
let regrasDeTriagem = null;

// Elementos do Chat
const lista = document.getElementById("mensagens");
const formulario = document.getElementById("envio");
const campo = document.getElementById("texto");
const botaoEnviar = document.getElementById("enviar");
const aviso = document.getElementById("aviso");
const chatWindow = document.getElementById("chat-window");
const chatTrigger = document.getElementById("chat-trigger");
const botaoModoAjudando = document.getElementById("modo-ajudando");
const botaoMicrofone = document.getElementById("microfone");
const iconeMicrofone = document.getElementById("microfone-icone");
const contagemMicrofone = document.getElementById("microfone-contagem");

let pedidoAtual = null;
let regrasDeRisco = null;
// Estado exclusivo em memória da conversa (nunca gravado no armazenamento do navegador)
let modoAjudando = false;
let textoAguardandoAlerta = "";
let sugestoesConversa = [];

function atualizarBotaoAjudando() {
  if (!botaoModoAjudando) return;
  botaoModoAjudando.setAttribute("aria-pressed", String(modoAjudando));
  botaoModoAjudando.classList.toggle("active", modoAjudando);
}

botaoModoAjudando?.addEventListener("click", () => {
  modoAjudando = !modoAjudando;
  atualizarBotaoAjudando();
});

fetch(REGRAS_DE_RISCO)
  .then((resposta) => (resposta.ok ? resposta.json() : Promise.reject(resposta.status)))
  .then((dados) => {
    regrasDeRisco = Risco.compilar(dados);
  })
  .catch(() => {});

fetch(REGRAS_DE_BENEFICIOS)
  .then((resposta) => (resposta.ok ? resposta.json() : Promise.reject(resposta.status)))
  .then((dados) => {
    regrasDeBeneficios = dados;
    if (secaoAtual === "benefits") renderizarBeneficios();
  })
  .catch(() => {});

fetch(REGRAS_DE_TRIAGEM)
  .then((resposta) => (resposta.ok ? resposta.json() : Promise.reject(resposta.status)))
  .then((dados) => {
    regrasDeTriagem = dados;
    if (secaoAtual === "fonar") renderizarFonar();
  })
  .catch(() => {});

// Carrega os serviços verificados do DF a partir do backend (sem enviar dados da usuária)
fetch(ROTA_REDE)
  .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
  .then((listaServicos) => {
    if (Array.isArray(listaServicos) && listaServicos.length) {
      servicosRedeDF = listaServicos;
      if (secaoAtual === "places") renderizarLocais();
    }
  })
  .catch(() => {});

// GET sem parâmetros: só as faixas do DF. O CEP digitado nunca vai ao servidor.
fetch(ROTA_CEP)
  .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
  .then((faixas) => {
    if (Array.isArray(faixas)) {
      faixasCepDF = faixas;
      if (secaoAtual === "places") renderizarLocais();
    }
  })
  .catch(() => {});

// =========================================================================
// SAÍDA RÁPIDA E APAGAR DADOS SALVOS
// =========================================================================
function sair() {
  // Primeiro a gravação: o microfone desliga antes de qualquer outra coisa.
  if (typeof Gravacao !== "undefined") Gravacao.cancelar();
  apagarConversa();
  respostasFonar = {};
  ordemRespostasFonar = [];
  if (typeof Perfil !== "undefined") Perfil.apagar();
  window.location.replace(SITE_NEUTRO);
}

function apagarConversa() {
  // Para a gravação sem enviar, desliga o microfone e ignora uma transcrição que ainda chegue.
  if (typeof Gravacao !== "undefined") Gravacao.cancelar();
  atualizarBotaoMicrofone();
  if (pedidoAtual) pedidoAtual.abort();
  pedidoAtual = null;
  textoAguardandoAlerta = "";
  sugestoesConversa = [];
  modoAjudando = false;
  atualizarBotaoAjudando();
  if (campo) campo.value = "";
  if (lista) lista.replaceChildren();
}

function apagarMeusDados() {
  if (typeof Perfil !== "undefined") {
    perfilUsuario = Perfil.apagar();
  }
  respostasFonar = {};
  ordemRespostasFonar = [];
  etapaAtualWizard = 0;
  atualizarStatusPerfilUI();
  if (["benefits", "rights", "places"].includes(secaoAtual)) {
    irParaSecao("home");
  } else if (secaoAtual === "screening") {
    renderizarWizard();
  }
  mostrarToast("Seus dados foram apagados deste navegador com segurança.");
}

function mostrarToast(mensagem) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = mensagem;
  toast.hidden = false;
  clearTimeout(mostrarToast._timer);
  mostrarToast._timer = setTimeout(() => {
    toast.hidden = true;
  }, 3400);
}

document.getElementById("sair").addEventListener("click", sair);
document.getElementById("apagar-dados")?.addEventListener("click", apagarMeusDados);
document.getElementById("apagar-dados-menu")?.addEventListener("click", apagarMeusDados);

document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape") return;
  // Se o chat flutuante estiver aberto, Esc fecha apenas o diálogo do chat
  if (chatWindow && !chatWindow.hidden) {
    alternarChat(false);
    return;
  }
  // Se o menu mobile estiver aberto, Esc fecha apenas o menu
  const menuLateral = document.getElementById("sidebar");
  if (menuLateral && menuLateral.classList.contains("sidebar-open")) {
    fecharMenuMobile();
    return;
  }
  // Se o foco estiver dentro de um campo de texto ou seletor, tira o foco sem apagar o perfil
  const ativo = document.activeElement;
  if (ativo && ["INPUT", "TEXTAREA", "SELECT"].includes(ativo.tagName)) {
    ativo.blur();
    return;
  }
  sair();
});
// Se a página fechar normalmente, limpa apenas a conversa em memória (mantendo o perfil salvo no cache local).
window.addEventListener("pagehide", apagarConversa);

// =========================================================================
// NAVEGAÇÃO ENTRE SEÇÕES E CONTROLE DE ACESSO AOS BLOCOS
// =========================================================================
const NOMES_BLOCOS = {
  benefits: "Benefícios e Auxílios Financeiros",
  rights: "Direitos e Leis que Protegem Você",
  places: "Locais de Atendimento no DF",
};

function irParaSecao(destino) {
  const exigePerfil = ["benefits", "rights", "places"].includes(destino);
  const estaCompleto = typeof Perfil !== "undefined" && Perfil.completo(perfilUsuario);

  // Se o bloco exige o formulário e ele ainda não foi respondido, leva primeiro ao formulário
  // e guarda qual bloco ela queria abrir para redirecionar assim que concluir!
  if (exigePerfil && !estaCompleto) {
    destinoAposPerfil = destino;
    const primeiraPendente = DadosRedeLilas.ETAPAS_PERFIL.findIndex(
      (etapa) => !perfilUsuario[etapa.campo]
    );
    etapaAtualWizard = primeiraPendente >= 0 ? primeiraPendente : 0;
    secaoAtual = "screening";
  } else {
    secaoAtual = destino;
  }

  fecharMenuMobile();

  // Mostra apenas a seção ativa
  const secoes = ["home", "screening", "benefits", "rights", "places", "fonar"];
  for (const id of secoes) {
    const el = document.getElementById(`sec-${id}`);
    if (el) {
      el.hidden = id !== secaoAtual;
      if (id === secaoAtual) {
        el.classList.remove("page-enter");
        void el.offsetWidth;
        el.classList.add("page-enter");
      }
    }
  }

  // Atualiza item ativo na sidebar
  document.querySelectorAll(".nav-item[data-nav]").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-nav") === secaoAtual);
  });

  if (secaoAtual === "screening") renderizarWizard();
  if (secaoAtual === "benefits") renderizarBeneficios();
  if (secaoAtual === "rights") renderizarDireitos();
  if (secaoAtual === "places") renderizarLocais();
  if (secaoAtual === "fonar") renderizarFonar();

  window.scrollTo({ top: 0, behavior: "smooth" });
}

function atualizarStatusPerfilUI() {
  if (typeof Perfil === "undefined" || typeof DadosRedeLilas === "undefined") return;
  const respondidos = Perfil.progresso(perfilUsuario);
  const total = DadosRedeLilas.ETAPAS_PERFIL.length;
  const completo = Perfil.completo(perfilUsuario);

  const badgeMenu = document.getElementById("nav-badge-perfil");
  if (badgeMenu) {
    badgeMenu.textContent = completo ? "Pronto" : `${respondidos}/${total}`;
    badgeMenu.classList.toggle("done", completo);
  }

  // Atualiza os badges e CTAs dos 3 blocos personalizados na home
  ["benefits", "rights", "places"].forEach((bloco) => {
    const statusBadge = document.querySelector(`[data-card-status="${bloco}"]`);
    const ctaText = document.querySelector(`[data-card-cta="${bloco}"]`);
    if (statusBadge) {
      statusBadge.textContent = completo ? "Personalizado para você" : "Requer perfil rápido";
      statusBadge.classList.toggle("card-badge--ready", completo);
    }
    if (ctaText) {
      const mapas = {
        benefits: completo ? "Ver meus benefícios compatíveis" : "Responder perfil e ver benefícios",
        rights: completo ? "Ver direitos e leis aplicáveis" : "Responder perfil e ver direitos",
        places: completo ? `Ver locais em ${perfilUsuario.ra || "minha região"}` : "Responder perfil e ver locais",
      };
      ctaText.textContent = mapas[bloco];
    }
  });

  // Atualiza o banner de perfil na Home
  const banner = document.getElementById("profile-banner");
  const bannerTitle = document.getElementById("banner-title");
  const bannerBadge = document.getElementById("banner-badge");
  const bannerDesc = document.getElementById("banner-desc");
  const bannerBtnTexto = document.getElementById("banner-btn-texto");
  const heroBtnTexto = document.getElementById("btn-hero-triagem-texto");

  if (banner) banner.classList.toggle("completed", completo);
  if (completo) {
    if (bannerTitle) bannerTitle.textContent = "Seu perfil está salvo neste navegador";
    if (bannerBadge) bannerBadge.textContent = `${total}/${total} respondidas`;
    if (bannerDesc) {
      bannerDesc.textContent = `Região: ${perfilUsuario.ra} · Renda: ${Perfil.textoDaRenda(perfilUsuario.renda)}. Todos os blocos abaixo já estão liberados para você sem precisar responder de novo.`;
    }
    if (bannerBtnTexto) bannerBtnTexto.textContent = "Atualizar minhas respostas";
    if (heroBtnTexto) heroBtnTexto.textContent = "Ver meus benefícios e direitos";
  } else {
    if (bannerTitle) bannerTitle.textContent = "Personalize sua experiência sem cadastro";
    if (bannerBadge) bannerBadge.textContent = respondidos > 0 ? `${respondidos}/${total} preenchidas` : "Leva 1 minuto";
    if (bannerDesc) {
      bannerDesc.textContent =
        "Responda o formulário rápido uma única vez para liberar as respostas personalizadas nos blocos abaixo. Fica salvo apenas neste navegador e você pode apagar quando quiser.";
    }
    if (bannerBtnTexto) bannerBtnTexto.textContent = respondidos > 0 ? "Continuar meu perfil" : "Preencher meu perfil";
    if (heroBtnTexto) heroBtnTexto.textContent = "Responder perfil rápido";
  }
}

// =========================================================================
// WIZARD DE PERFIL (COM ANIMAÇÕES SLIDE-IN / SLIDE-BACK DO FIGMA CODE)
// =========================================================================
function renderizarWizard() {
  const etapas = DadosRedeLilas.ETAPAS_PERFIL;
  const etapa = etapas[etapaAtualWizard];
  if (!etapa) return;

  const avisoDestino = document.getElementById("wizard-destination-notice");
  if (avisoDestino) {
    const completo = Perfil.completo(perfilUsuario);
    if (!completo && NOMES_BLOCOS[destinoAposPerfil]) {
      avisoDestino.hidden = false;
      avisoDestino.textContent = `Complete as perguntas abaixo uma única vez para abrir: ${NOMES_BLOCOS[destinoAposPerfil]}.`;
    } else {
      avisoDestino.hidden = true;
    }
  }

  document.getElementById("wizard-counter").textContent = `Etapa ${etapaAtualWizard + 1} de ${etapas.length}`;
  document.getElementById("wizard-progress-fill").style.width = `${((etapaAtualWizard + 1) / etapas.length) * 100}%`;
  document.getElementById("wizard-why-text").textContent = etapa.motivo;

  // Renderiza as abas superiores
  const tabsEl = document.getElementById("wizard-step-tabs");
  tabsEl.replaceChildren();
  etapas.forEach((item, idx) => {
    const respondida = Boolean(perfilUsuario[item.campo]);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-selected", String(idx === etapaAtualWizard));
    btn.className = `step-tab ${idx === etapaAtualWizard ? "active" : ""} ${respondida ? "done" : ""}`;
    btn.innerHTML = `<span class="step-tab-num">${idx + 1}</span><span>${item.aba}</span>`;
    btn.addEventListener("click", () => {
      direcaoWizard = idx >= etapaAtualWizard ? "slide-in" : "slide-back";
      etapaAtualWizard = idx;
      renderizarWizard();
    });
    tabsEl.append(btn);
  });

  // Renderiza o painel da pergunta com animação de transição
  const painel = document.getElementById("wizard-question-panel");
  painel.className = `question-panel ${direcaoWizard}`;
  painel.replaceChildren();

  const titulo = document.createElement("h2");
  titulo.textContent = etapa.pergunta;
  const sub = document.createElement("p");
  sub.textContent = etapa.ajuda;

  const gradeOpcoes = document.createElement("div");
  gradeOpcoes.className = "option-list";
  gradeOpcoes.setAttribute("role", "group");
  gradeOpcoes.setAttribute("aria-label", etapa.pergunta);

  const valorAtual = perfilUsuario[etapa.campo] || "";

  // "select_E_opcoes" (etapa Localização): as 37 RAs num select nativo, e as opções especiais
  // ("Moro fora do Distrito Federal" e "Prefiro não informar") em botões abaixo dele.
  const opcoesDoSelect =
    etapa.tipo === "select_E_opcoes" ? etapa.opcoes.filter((opcao) => DadosRedeLilas.RAS_DF.includes(opcao)) : [];
  let campoSelect = null;
  if (opcoesDoSelect.length) {
    campoSelect = document.createElement("div");
    campoSelect.className = "filter-field wizard-select";
    const rotulo = document.createElement("label");
    rotulo.htmlFor = "wizard-select-ra";
    rotulo.textContent = "Região Administrativa";
    const select = document.createElement("select");
    select.id = "wizard-select-ra";
    const vazia = document.createElement("option");
    vazia.value = "";
    vazia.textContent = "Escolha sua RA";
    select.append(vazia);
    opcoesDoSelect.forEach((opcao) => {
      const op = document.createElement("option");
      op.value = opcao;
      op.textContent = opcao;
      select.append(op);
    });
    select.value = opcoesDoSelect.includes(valorAtual) ? valorAtual : "";
    select.addEventListener("change", () => {
      if (select.value) selecionarOpcaoPerfil(etapa.campo, select.value);
    });
    campoSelect.append(rotulo, select);
  }

  etapa.opcoes.forEach((opcao) => {
    if (opcoesDoSelect.includes(opcao)) return;
    const botaoOpcao = document.createElement("button");
    botaoOpcao.type = "button";
    const selecionado = valorAtual === opcao;
    botaoOpcao.className = `option ${selecionado ? "selected" : ""}`;
    botaoOpcao.setAttribute("aria-pressed", String(selecionado));
    botaoOpcao.innerHTML = `<span class="radio-dot"></span><span>${opcao}</span>`;
    botaoOpcao.addEventListener("click", () => {
      selecionarOpcaoPerfil(etapa.campo, opcao);
    });
    gradeOpcoes.append(botaoOpcao);
  });

  painel.append(titulo, sub);
  if (campoSelect) painel.append(campoSelect);
  if (etapa.campoValor) painel.append(criarCampoValor(etapa, gradeOpcoes));
  painel.append(gradeOpcoes);

  const btnAnterior = document.getElementById("wizard-prev-btn");
  btnAnterior.disabled = etapaAtualWizard === 0;
  btnAnterior.style.opacity = etapaAtualWizard === 0 ? "0.45" : "1";

  const btnProximoTexto = document.getElementById("wizard-next-text");
  btnProximoTexto.textContent =
    etapaAtualWizard === etapas.length - 1 ? "Concluir e abrir orientações" : "Próxima pergunta";
}

// Campo opcional para digitar a renda aproximada ou o número de pessoas (#217). Salva enquanto a usuária digita, porque no iPhone
// tocar em "Próxima pergunta" pode não tirar o foco do campo. Sem um valor válido, vale a faixa marcada.
function criarCampoValor(etapa, gradeOpcoes) {
  const valorAtual = perfilUsuario[etapa.campo] || "";
  const faixaMarcada = etapa.opcoes.includes(valorAtual) ? valorAtual : "";

  const caixa = document.createElement("div");
  caixa.className = "filter-field wizard-select";
  const rotulo = document.createElement("label");
  rotulo.htmlFor = "wizard-valor";
  rotulo.textContent = etapa.campoValor.rotulo;
  const entrada = document.createElement("input");
  entrada.id = "wizard-valor";
  entrada.type = "text";
  entrada.inputMode = "numeric";
  entrada.autocomplete = "off";
  entrada.value = faixaMarcada ? "" : valorAtual;
  entrada.setAttribute("aria-describedby", "wizard-valor-ajuda");
  const ajuda = document.createElement("small");
  ajuda.id = "wizard-valor-ajuda";
  ajuda.textContent = etapa.campoValor.ajuda;

  entrada.addEventListener("input", () => {
    const valor = Perfil.valorDigitado(etapa.campo, entrada.value);
    perfilUsuario[etapa.campo] = valor === null ? faixaMarcada : String(valor);
    perfilUsuario = Perfil.salvar(perfilUsuario);
    entrada.setAttribute("aria-invalid", String(valor === null && entrada.value.trim() !== ""));
    gradeOpcoes.querySelectorAll("button.option").forEach((botao, i) => {
      const marcada = etapa.opcoes[i] === perfilUsuario[etapa.campo];
      botao.classList.toggle("selected", marcada);
      botao.setAttribute("aria-pressed", String(marcada));
    });
    atualizarStatusPerfilUI();
  });

  caixa.append(rotulo, entrada, ajuda);
  return caixa;
}

function selecionarOpcaoPerfil(campo, valor) {
  perfilUsuario[campo] = valor;
  perfilUsuario = Perfil.salvar(perfilUsuario);
  atualizarStatusPerfilUI();
  renderizarWizard();
}

function avancarWizard() {
  const etapas = DadosRedeLilas.ETAPAS_PERFIL;
  const etapa = etapas[etapaAtualWizard];
  // Se a usuária clicar em "Próxima pergunta" sem marcar nada, registra "Prefiro não informar" para não travá-la
  if (!perfilUsuario[etapa.campo]) {
    perfilUsuario[etapa.campo] = "Prefiro não informar";
    perfilUsuario = Perfil.salvar(perfilUsuario);
    atualizarStatusPerfilUI();
  }

  if (etapaAtualWizard < etapas.length - 1) {
    direcaoWizard = "slide-in";
    etapaAtualWizard++;
    renderizarWizard();
  } else {
    mostrarToast("Perfil salvo no navegador! Mostrando suas orientações personalizadas.");
    irParaSecao(destinoAposPerfil || "benefits");
  }
}

document.getElementById("wizard-prev-btn")?.addEventListener("click", () => {
  if (etapaAtualWizard > 0) {
    direcaoWizard = "slide-back";
    etapaAtualWizard--;
    renderizarWizard();
  }
});

document.getElementById("wizard-next-btn")?.addEventListener("click", avancarWizard);

// =========================================================================
// RENDERIZAÇÃO DOS BLOCOS PERSONALIZADOS
// =========================================================================
function criarChipsResumoPerfil(containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;
  container.replaceChildren();
  const itens = [
    { rotulo: "RA", valor: perfilUsuario.ra },
    { rotulo: "Moradia", valor: perfilUsuario.moradia },
    { rotulo: "Renda", valor: Perfil.textoDaRenda(perfilUsuario.renda) },
    { rotulo: "Dependentes", valor: perfilUsuario.filhos },
    { rotulo: "CadÚnico", valor: perfilUsuario.cadunico },
    { rotulo: "Medida Protetiva", valor: perfilUsuario.medida_protetiva },
  ];
  for (const item of itens) {
    if (!item.valor) continue;
    const chip = document.createElement("span");
    chip.className = "profile-chip";
    chip.textContent = `${item.rotulo}: ${item.valor}`;
    container.append(chip);
  }
}

function abrirEtapaFormulario(campo, destino = "benefits") {
  const etapas = (typeof DadosRedeLilas !== "undefined" && DadosRedeLilas.ETAPAS_PERFIL) || [];
  const indice = etapas.findIndex((e) => e.campo === campo);
  etapaAtualWizard = indice >= 0 ? indice : 0;
  destinoAposPerfil = destino;
  irParaSecao("screening");
}

function nomeAbaEtapa(campo) {
  const etapas = (typeof DadosRedeLilas !== "undefined" && DadosRedeLilas.ETAPAS_PERFIL) || [];
  const etapa = etapas.find((e) => e.campo === campo);
  return (etapa && etapa.aba) || campo;
}

function etapaFaltanteParaBeneficio(item, entradaPerfil) {
  const e = entradaPerfil || {};
  const faltas = Array.isArray(item && item.falta) ? item.falta : [];
  const naoInformado = (v) => v === undefined || v === null || v === "" || v === "prefiro_nao_informar";

  for (const textoFalta of faltas) {
    const f = String(textoFalta || "").toLowerCase();
    if (f.includes("acompanhamento psicossocial") && naoInformado(e.acompanhamento_psicossocial)) {
      return "acompanhamento_psicossocial";
    }
    if (f.includes("medida protetiva") || f.includes("boletim de ocorrência")) {
      if (naoInformado(e.medida_protetiva)) return "medida_protetiva";
      if (naoInformado(e.boletim_ocorrencia)) return "boletim_ocorrencia";
    }
    if (f.includes("idade") || f.includes("deficiência")) {
      if (naoInformado(e.deficiencia)) return "deficiencia";
      if (naoInformado(e.idade)) return "idade";
    }
    if (f.includes("sair emergencialmente") || f.includes("imóvel alugado") || f.includes("moradia")) {
      if (naoInformado(e.necessidade_moradia)) return "moradia";
    }
    if (f.includes("distrito federal") && naoInformado(e.localizacao)) {
      return "ra";
    }
    // Renda e pessoas: não informadas, ou marcadas numa opção que cruza o limite (#217). Nos dois casos falta o valor.
    if (f.includes("informar a renda total")) {
      return "renda";
    }
    if (f.includes("informar o número de pessoas")) {
      return "pessoas_casa";
    }
    if (f.includes("cadúnico") && naoInformado(e.cadunico)) {
      return "cadunico";
    }
  }
  return null;
}

function tomDoStatusBeneficio(status, rotulo) {
  if (status === "provavel") return "good";
  if (status === "depende_decisao_judicial" || status === "faltam_informacoes") return "warm";
  if (rotulo === "Não aplicável por enquanto") return "warm";
  return "neutral";
}

function renderizarBeneficios() {
  criarChipsResumoPerfil("benefits-profile-chips");

  const container = document.getElementById("benefits-list");
  if (!container) return;
  container.replaceChildren();

  // Usa o avaliador determinístico oficial (web/beneficios.js + regras/beneficios.json)
  if (typeof Beneficios !== "undefined" && regrasDeBeneficios) {
    const entradaPerfil =
      typeof Perfil !== "undefined" && Perfil.paraAvaliacaoBeneficios
        ? Perfil.paraAvaliacaoBeneficios(perfilUsuario)
        : perfilUsuario;
    const avaliados = Beneficios.avaliar(regrasDeBeneficios, entradaPerfil);
    const detalhesMapa = (typeof DadosRedeLilas !== "undefined" && DadosRedeLilas.DETALHES_BENEFICIOS) || {};

    // Ordena priorizando Aluguel Social DF e Auxílio-aluguel ou mantendo a relevância
    const ordemPreferida = ["aluguel_social_df", "auxilio_aluguel", "bolsa_familia", "bpc"];
    avaliados.sort((a, b) => ordemPreferida.indexOf(a.id) - ordemPreferida.indexOf(b.id));

    avaliados.forEach((item, idx) => {
      const infoExtra = detalhesMapa[item.id] || {};
      const titulo = infoExtra.titulo || item.id;
      const esfera = infoExtra.esfera || "Benefício Social";
      const valorRef = infoExtra.valor || "";
      const resumo = infoExtra.resumo || item.aviso || "";
      const tom = tomDoStatusBeneficio(item.status, item.rotulo);

      const card = document.createElement("article");
      card.className = `recommendation ${idx === 0 ? "rec-open" : ""}`;

      const head = document.createElement("button");
      head.type = "button";
      head.className = "rec-head";
      head.innerHTML = `
        <span class="rec-symbol">${ICONES.benefit}</span>
        <div>
          <div class="rec-meta">
            <span class="status ${tom}">${item.rotulo}</span>
            <span>${esfera}</span>
            ${valorRef ? `<span>· ${valorRef}</span>` : ""}
          </div>
          <h2>${titulo}</h2>
          <p>${resumo}</p>
        </div>
        <span class="rec-chevron">${ICONES.chevron}</span>
      `;

      const body = document.createElement("div");
      body.className = "rec-body";
      body.hidden = idx !== 0;

      const motivosHtml = (item.motivos || [])
        .map((m, i) => `<li><span class="rec-step-num">${i + 1}</span><p class="rec-step-text">${m}</p></li>`)
        .join("");

      const faltaHtml = (item.falta || [])
        .map((f, i) => `<li><span class="rec-step-num">${i + 1}</span><p class="rec-step-text">${f}</p></li>`)
        .join("");

      const fontesTexto = (item.fontes || [])
        .map(
          (f) =>
            `${f.norma}, ${f.artigo} (vigência: ${dataBrasileira(f.inicio_vigencia)} · verificado em ${dataBrasileira(f.data_verificacao)})`
        )
        .join(" · ");

      const campoFaltante =
        item.status === "faltam_informacoes"
          ? etapaFaltanteParaBeneficio(item, entradaPerfil)
          : null;

      body.innerHTML = `
        <h3>Análise dos critérios para o seu perfil</h3>
        <ul>${motivosHtml}</ul>
        ${
          faltaHtml
            ? `<h3>O que falta ou próximos passos</h3><ol>${faltaHtml}</ol>`
            : ""
        }
        ${
          campoFaltante
            ? `<p><button type="button" class="secondary-button benefit-shortcut-btn" data-responder-etapa="${campoFaltante}">Responder "${nomeAbaEtapa(campoFaltante)}" no formulário</button></p>`
            : ""
        }
        <div class="where">
          <strong>Onde solicitar:</strong> ${item.onde_pedir}<br>
          <strong>Aviso importante:</strong> ${item.aviso}<br>
          <small>Referência legal: ${fontesTexto}</small>
        </div>
      `;

      body.querySelector("[data-responder-etapa]")?.addEventListener("click", () => {
        abrirEtapaFormulario(campoFaltante, "benefits");
      });

      head.addEventListener("click", () => {
        const aberto = card.classList.toggle("rec-open");
        body.hidden = !aberto;
      });

      card.append(head, body);
      container.append(card);
    });
  }
}

function renderizarDireitos() {
  criarChipsResumoPerfil("rights-profile-chips");

  const callout = document.getElementById("rights-personalized-callout");
  if (callout) {
    const notas = [];
    if (perfilUsuario.medida_protetiva === "Ainda não fiz BO nem pedi medida protetiva") {
      notas.push(
        "<strong>Para o seu momento:</strong> Você informou que ainda não possui medida protetiva. Pela <strong>Lei 14.550/2023</strong>, você pode pedir Medida Protetiva de Urgência com base apenas no seu depoimento na DEAM ou na Defensoria Pública, sem depender de inquérito ou provas prévias."
      );
    }
    if (
      perfilUsuario.estado_civil === "Casada ou em união estável" ||
      perfilUsuario.estado_civil === "Separada recentemente / em processo de separação"
    ) {
      notas.push(
        "<strong>Patrimônio, moradia e união:</strong> Mesmo em casamento ou união estável, sair do lar para se proteger não configura abandono de lar nem perda de direitos sobre os bens ou a guarda dos filhos (Lei 11.340/2006, arts. 22 a 24). O Juizado também pode determinar a restituição de bens e documentos retidos pelo agressor."
      );
    }
    if (perfilUsuario.inss === "Trabalho com carteira assinada (CLT)") {
      notas.push(
        "<strong>Proteção do seu trabalho:</strong> Como você trabalha com carteira assinada, o <strong>art. 9º, § 2º, II da Lei Maria da Penha</strong> assegura a manutenção do seu vínculo trabalhista por até 6 meses caso precise se afastar por segurança."
      );
    }
    if (perfilUsuario.filhos && perfilUsuario.filhos.startsWith("Sim")) {
      notas.push(
        "<strong>Proteção dos seus filhos:</strong> Você tem prioridade de matrícula ou transferência dos seus filhos em escola próxima ao novo endereço, com sigilo total dos dados (Lei 11.340/2006, art. 9º, § 7º)."
      );
    }
    callout.innerHTML =
      notas.join("<br><br>") ||
      "<strong>Seus direitos estão protegidos:</strong> Confira abaixo os principais artigos da Lei Maria da Penha e do Código Penal explicados em linguagem simples.";
  }

  const container = document.getElementById("rights-list");
  if (!container) return;
  container.replaceChildren();

  DadosRedeLilas.DIREITOS_LEIS.forEach((lei, idx) => {
    const card = document.createElement("article");
    card.className = `recommendation ${idx < 2 ? "rec-open" : ""}`;

    const head = document.createElement("button");
    head.type = "button";
    head.className = "rec-head";
    head.innerHTML = `
      <span class="rec-symbol">${ICONES.scale}</span>
      <div>
        <div class="rec-meta">
          <span class="status neutral">${lei.tag}</span>
          <span>${lei.verificacao}</span>
        </div>
        <h2>${lei.titulo}</h2>
        <p>${lei.destaque}</p>
      </div>
      <span class="rec-chevron">${ICONES.chevron}</span>
    `;

    const body = document.createElement("div");
    body.className = "rec-body";
    body.hidden = idx >= 2;
    body.innerHTML = `
      <p style="font-size: 13.5px; line-height: 1.65; color: #362e47;">${lei.resumo}</p>
      <div class="where">
        <strong>Referência legal conferida:</strong> ${lei.tag} · ${lei.verificacao}
      </div>
    `;

    head.addEventListener("click", () => {
      const aberto = card.classList.toggle("rec-open");
      body.hidden = !aberto;
    });

    card.append(head, body);
    container.append(card);
  });
}

function formatarFonteUrl(url) {
  if (!url) return "GDF";
  return String(url)
    .replace(/^https?:\/\/(www\.)?/, "")
    .split("/")[0];
}

const RAS_SEM_LOCAL = ["Prefiro não informar", "prefiro_nao_informar", "Outra RA do DF", "Moro fora do Distrito Federal"];

// Os dados da rede gravam "SCIA/Estrutural", e o site usa "Estrutural (SCIA)". Com web/rede.js, vale
// Rede.nomeNoSite; sem ele (falha de rede ou erro num navegador antigo), a mesma troca aqui.
function nomeDaRaNoSite(ra) {
  if (typeof Rede !== "undefined" && typeof Rede.nomeNoSite === "function") return Rede.nomeNoSite(ra);
  return ra === "SCIA/Estrutural" ? "Estrutural (SCIA)" : ra;
}

function ordenarLocaisSemRede(servicos, raAlvo, tipo) {
  // Só se web/rede.js não carregar: mesma RA primeiro, depois os plantões 24 horas.
  return servicos
    .filter((s) => !tipo || s.tipo === tipo)
    .slice()
    .sort((a, b) => {
      const aRa = raAlvo && nomeDaRaNoSite(a.ra) === raAlvo ? 0 : 1;
      const bRa = raAlvo && nomeDaRaNoSite(b.ra) === raAlvo ? 0 : 1;
      if (aRa !== bRa) return aRa - bRa;
      return (String(a.horario).includes("24 horas") ? 0 : 1) - (String(b.horario).includes("24 horas") ? 0 : 1);
    });
}

function situacaoSemRede(escolhida, servicos) {
  // Só se web/rede.js não carregar: sem RA de ordenação nem vizinhas. Conta os serviços da própria RA na
  // lista já filtrada pelo tipo, como Rede.situacao, para o aviso não dizer que há unidade onde não há.
  if (escolhida === "Moro fora do Distrito Federal") return { caso: "fora_do_df", ra: null, vizinhas: [] };
  if (!escolhida || RAS_SEM_LOCAL.includes(escolhida)) return { caso: "sem_ra", ra: null, vizinhas: [] };
  const proprios = servicos.filter((s) => nomeDaRaNoSite(s.ra) === escolhida).length;
  return {
    caso: proprios ? "ra_com_servico" : "ra_sem_servico",
    ra: escolhida,
    raOrdenacao: null,
    vizinhas: [],
    proprios: proprios,
    semRede: true,
  };
}

// primeiro: o primeiro serviço da lista já ordenada, para o aviso citar o que de fato está no topo;
// primeiroPerto: se ele está na RA de ordenação, numa que ordena como ela ou numa vizinha.
// A ordem segue a fronteira entre as RAs, não a distância até a unidade (decisão da #215, 08/12/2026):
// o texto diz "regiões vizinhas por fronteira", e não "próximas" (ex.: Itapoã e Fercal, para Planaltina).
function textoDoAvisoDaRede(situacao, primeiro, primeiroPerto) {
  if (situacao.caso === "fora_do_df") {
    // Spec rede-atendimento, "Usuária fora do DF": a lista cobre só o DF, e o Ligue 180 vem antes dela.
    return (
      "<strong>Você informou que mora fora do Distrito Federal.</strong> Esta lista mostra só serviços do DF. " +
      'Para orientação em qualquer lugar do Brasil, ligue <a href="tel:180">180</a> (gratuito, 24 horas).'
    );
  }
  if (situacao.caso === "sem_ra") {
    return "<strong>Escolha sua RA para ver primeiro os locais da sua região.</strong> Por enquanto, os plantões 24 horas vêm primeiro.";
  }
  const ra = situacao.ra;
  const regiao = `<strong>Região selecionada: ${ra}</strong> — `;
  if (situacao.caso === "ra_com_servico") {
    // Ex.: Varjão -> depois, as do Plano Piloto (a RA de ordenação, que não é vizinha) e as das vizinhas.
    const depois = situacao.semRede
      ? "os plantões 24 horas"
      : situacao.raOrdenacao !== ra
        ? `as de ${situacao.raOrdenacao} e das regiões vizinhas por fronteira`
        : "as das regiões vizinhas por fronteira";
    return `${regiao}No topo, ${situacao.proprios} unidade(s) em ${ra}. Depois, ${depois} e as demais do DF.`;
  }
  // Sem serviço na própria RA: o texto cita a RA do primeiro serviço da lista, que depende do tipo
  // escolhido (ex.: Água Quente -> Recanto das Emas; Águas Claras -> Arniqueira; só DEAM -> outra RA).
  if (!primeiro) return `${regiao}Não há unidade em ${ra} nesta lista.`;
  if (situacao.semRede || !primeiroPerto) {
    // Sem web/rede.js, ou nenhuma unidade deste tipo perto (ex.: só DEAM, com Água Quente).
    const perto = situacao.semRede ? "" : " nem nas regiões vizinhas por fronteira";
    return `${regiao}Não há unidade em ${ra}${perto}. No topo, os plantões 24 horas; depois, as demais do DF.`;
  }
  return `${regiao}Não há unidade em ${ra}. No topo, as de ${nomeDaRaNoSite(primeiro.ra)} e das regiões vizinhas por fronteira; depois, as demais do DF.`;
}

// Endereço no mapa e cópia do endereço (s7-rede-mapa). Só o endereço e o CEP, sem o nome nem o tipo da
// unidade: a busca fica no histórico do Maps, e "DEAM" ou "Mulher" ali diriam o que foi procurado.
const AVISO_DO_MAPA = "O mapa abre fora deste app, e a busca pode ficar no histórico do Maps.";

// O mesmo texto vai para a busca e para a cópia: endereço, CEP quando houver e "DF" quando o endereço não
// termina com o estado (ex.: "S/N Paranoá"), para o Maps não procurar em outro estado. Só vale o "DF" do
// fim: em "DF 150 Km 12 … Sobradinho" (rodovia) ou "IGES-DF" (instituição), o "DF" não é o estado.
const ESTADO_NO_FIM = /(^|[\s,/–-])DF\s*$|Distrito Federal/i;

function enderecoDoServico(servico) {
  const endereco = String(servico.endereco || "").trim();
  const partes = [endereco];
  const cep = String(servico.cep || "").trim();
  if (cep) partes.push(cep);
  if (!ESTADO_NO_FIM.test(endereco)) partes.push("DF");
  return partes.join(", ");
}

function linkDoMapa(servico) {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(enderecoDoServico(servico))}`;
}

// status: a linha aria-live do cartão. Não finge que copiou quando o navegador recusa.
function copiarEnderecoDoLocal(servico, status) {
  const falhou = () => {
    status.textContent = "Não foi possível copiar. Selecione o endereço acima.";
    return false;
  };
  const areaDeTransferencia = typeof navigator !== "undefined" ? navigator.clipboard : undefined;
  if (!areaDeTransferencia || typeof areaDeTransferencia.writeText !== "function") return Promise.resolve(falhou());
  status.textContent = "";
  let copia;
  try {
    copia = areaDeTransferencia.writeText(enderecoDoServico(servico));
  } catch (_erro) {
    return Promise.resolve(falhou());
  }
  return Promise.resolve(copia).then(
    () => {
      status.textContent = "Endereço copiado";
      return true;
    },
    falhou
  );
}

// Serviços na ordem dos cartões da tela, para o botão "Copiar endereço" achar o seu pelo índice.
let locaisNaTela = [];

function renderizarLocais() {
  const selectRa = document.getElementById("filtro-ra");
  const selectTipo = document.getElementById("filtro-tipo");
  const avisoRa = document.getElementById("places-ra-notice");
  const container = document.getElementById("places-list");
  if (!container || !selectRa || !selectTipo) return;

  // Popula o filtro de RA
  if (!selectRa.options.length) {
    const opTodas = document.createElement("option");
    opTodas.value = "todas";
    opTodas.textContent = "Todas as Regiões Administrativas (mostrar todas as unidades)";
    selectRa.append(opTodas);
    DadosRedeLilas.RAS_DF.forEach((ra) => {
      if (RAS_SEM_LOCAL.includes(ra)) return;
      const op = document.createElement("option");
      op.value = ra;
      op.textContent = ra;
      selectRa.append(op);
    });
  }

  const opTodos = selectTipo.querySelector('option[value="todos"]');
  if (opTodos && servicosRedeDF.length) opTodos.textContent = `Todos os serviços (${servicosRedeDF.length} unidades)`;

  const valorPerfil = String(perfilUsuario.ra || "").trim();
  const raPerfil = valorPerfil && !RAS_SEM_LOCAL.includes(valorPerfil) ? valorPerfil : "";

  // Se a usuária ainda não mexeu manualmente no select, seleciona a RA do perfil dela (se existir no select)
  if (!selectRa.dataset.escolhidoManual) {
    const existeNoSelect = Array.from(selectRa.options).some((op) => op.value === raPerfil);
    selectRa.value = existeNoSelect ? raPerfil : "todas";
  }

  const tipoFiltro = selectTipo.value || "todos";
  const tipo = tipoFiltro === "todos" ? null : tipoFiltro;
  const temRede = typeof Rede !== "undefined" && typeof Rede.situacao === "function";
  // A RA escolhida no filtro vale mais que a do perfil; "Todas" volta para o perfil.
  // O CEP saiu do formulário e desta tela em 01/12/2026 (s6-ajustes-perfil): fora do DF vem da opção do perfil.
  const escolhida = selectRa.value !== "todas" ? selectRa.value : valorPerfil;
  const doTipo = servicosRedeDF.filter((s) => !tipo || s.tipo === tipo);
  const situacao = temRede ? Rede.situacao(escolhida, doTipo) : situacaoSemRede(escolhida, doTipo);
  const raAlvo = situacao.ra || "";

  const filtrados = temRede
    ? Rede.ordenar(servicosRedeDF, { ra: raAlvo || null, tipo: tipo, propriaRaPrimeiro: true })
    : ordenarLocaisSemRede(servicosRedeDF, raAlvo, tipo);

  // "mesma": serviço na RA dela. "ordenacao": na RA de ordenação ou numa que ordena como ela
  // (ex.: Arapoanga, para Planaltina). "fronteira": numa RA vizinha por fronteira da RA de ordenação,
  // ou numa que ordena como a vizinha (ex.: Fercal, que ordena como Sobradinho, para Planaltina).
  function grupo(s) {
    if (!raAlvo) return "";
    if (nomeDaRaNoSite(s.ra) === raAlvo) return "mesma";
    if (!temRede) return "";
    const doSite = Rede.raDoSite(s.ra);
    if (doSite === situacao.raOrdenacao) return "ordenacao";
    if (situacao.vizinhas.includes(doSite)) return "fronteira";
    return "";
  }

  if (avisoRa) {
    // Tabela "Avisos da tela de rede" do design da s6-ajustes-perfil (tarefa 2.3).
    avisoRa.hidden = false;
    avisoRa.innerHTML = textoDoAvisoDaRede(situacao, filtrados[0], Boolean(filtrados[0]) && grupo(filtrados[0]) !== "");
  }

  container.replaceChildren();
  locaisNaTela = filtrados;
  filtrados.forEach((s, indice) => {
    const g = grupo(s);
    const eh24h = String(s.horario).includes("24 horas");
    const card = document.createElement("article");
    card.className = `place-card ${g ? "match-ra" : ""}`;

    let badgeRa = `<span class="status neutral">${s.ra}</span>`;
    if (g === "mesma") {
      badgeRa = `<span class="status good">Na sua Região Administrativa (${s.ra})</span>`;
    } else if (g === "ordenacao") {
      badgeRa = `<span class="status good">Perto de ${raAlvo} (${s.ra})</span>`;
    } else if (g === "fronteira") {
      // A vizinha é da RA de ordenação (Água Quente -> vizinhas do Recanto das Emas). Quando o serviço está
      // numa RA agrupada, o selo diz em qual vizinha ela entra: "(Fercal, região de Sobradinho)".
      const doSite = Rede.raDoSite(s.ra);
      const onde = nomeDaRaNoSite(s.ra) === doSite ? s.ra : `${s.ra}, região de ${doSite}`;
      badgeRa = `<span class="status good">Vizinha de ${situacao.raOrdenacao} por fronteira (${onde})</span>`;
    }

    card.innerHTML = `
      <div class="place-badges">
        ${badgeRa}
        ${eh24h ? '<span class="status warm">Plantão 24 horas</span>' : `<span class="status neutral">${s.tipo}</span>`}
      </div>
      <h2>${s.nome}</h2>
      <p class="place-meta">
        <strong>Endereço:</strong> ${s.endereco}${s.cep ? ` · CEP ${s.cep}` : ""}<br>
        <strong>Horário:</strong> ${s.horario}<br>
        <strong>Telefones:</strong> ${s.telefone}
      </p>
      <div class="place-actions">
        <a class="place-action" href="${linkDoMapa(s)}" target="_blank" rel="noopener noreferrer" aria-describedby="aviso-mapa-${indice}">Ver no mapa</a>
        <button type="button" class="place-action" data-copiar="${indice}">Copiar endereço</button>
        <span class="place-copy-status" id="copia-${indice}" role="status" aria-live="polite"></span>
      </div>
      <p class="place-map-note" id="aviso-mapa-${indice}">${AVISO_DO_MAPA}</p>
      <div class="place-phone">
        <span>Fonte: ${formatarFonteUrl(s.fonte_url)} · verificado em ${dataBrasileira(s.data_verificacao)}</span>
        <strong>Confirme por telefone antes de ir</strong>
      </div>
    `;
    container.append(card);
  });
}

document.getElementById("filtro-ra")?.addEventListener("change", (e) => {
  e.target.dataset.escolhidoManual = "1";
  renderizarLocais();
});
document.getElementById("filtro-tipo")?.addEventListener("change", renderizarLocais);
document.getElementById("places-list")?.addEventListener("click", (e) => {
  const botao = e.target.closest("[data-copiar]");
  if (!botao) return;
  const indice = Number(botao.dataset.copiar);
  const status = document.getElementById(`copia-${indice}`);
  if (locaisNaTela[indice] && status) copiarEnderecoDoLocal(locaisNaTela[indice], status);
});

// =========================================================================
// AUTOAVALIAÇÃO DE RISCO (FONAR — web/triagem.js + regras/triagem_fonar.json)
// =========================================================================
function renderizarFonar() {
  const container = document.getElementById("fonar-questions");
  const box = document.getElementById("fonar-result-box");
  if (!container || !box) return;
  container.replaceChildren();

  // Usa o avaliador oficial de triagem determinística (s3-triagem-fonar)
  if (typeof Triagem !== "undefined" && regrasDeTriagem) {
    const avaliacao = Triagem.avaliar(regrasDeTriagem, respostasFonar);
    const idsRespondidos = ordemRespostasFonar.filter((k) => respostasFonar[k] !== undefined);

    if (!avaliacao.concluida && avaliacao.proxima_pergunta) {
      const p = avaliacao.proxima_pergunta;
      const card = document.createElement("div");
      card.className = "fonar-card slide-in";

      const cabecalho = document.createElement("div");
      cabecalho.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
          <span class="fonar-kicker">${p.bloco}</span>
          <span class="badge">Pergunta ${idsRespondidos.length + 1} de até ${(regrasDeTriagem.perguntas || []).length}</span>
        </div>
        <h2>${p.enunciado}</h2>
        ${
          p.aviso_cuidado
            ? `<p style="margin-top:6px; font-size:13px; color:#6b43a8; font-weight:600;">${p.aviso_cuidado}</p>`
            : ""
        }
      `;

      const opcoesDiv = document.createElement("div");
      opcoesDiv.className = "fonar-options";

      (p.opcoes || []).forEach((op) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `option ${respostasFonar[p.id] === op.id ? "selected" : ""}`;
        btn.innerHTML = `<span class="radio-dot"></span><span>${op.rotulo}</span>`;
        btn.addEventListener("click", () => {
          if (!ordemRespostasFonar.includes(p.id)) {
            ordemRespostasFonar.push(p.id);
          }
          respostasFonar[p.id] = op.id;
          renderizarFonar();
        });
        opcoesDiv.append(btn);
      });

      card.append(cabecalho, opcoesDiv);

      if (idsRespondidos.length > 0) {
        const acoes = document.createElement("div");
        acoes.style.cssText = "display:flex; justify-content:space-between; margin-top:16px; padding-top:12px; border-top:1px solid #eee6f9;";
        const btnVoltar = document.createElement("button");
        btnVoltar.type = "button";
        btnVoltar.className = "secondary-button";
        btnVoltar.textContent = "Voltar à pergunta anterior";
        btnVoltar.addEventListener("click", () => {
          const ultimaChave = ordemRespostasFonar.pop();
          if (ultimaChave !== undefined) {
            delete respostasFonar[ultimaChave];
          }
          renderizarFonar();
        });

        const btnLimpar = document.createElement("button");
        btnLimpar.type = "button";
        btnLimpar.className = "ghost-button";
        btnLimpar.textContent = "Reiniciar triagem";
        btnLimpar.addEventListener("click", () => {
          respostasFonar = {};
          ordemRespostasFonar = [];
          renderizarFonar();
        });

        acoes.append(btnVoltar, btnLimpar);
        card.append(acoes);
      }

      container.append(card);

      box.className = "fonar-result";
      box.innerHTML = `
        <h2>Toque em uma resposta para ir à próxima pergunta</h2>
        <p style="margin-top:6px; font-size:13.5px; color:#5e5470;">
          Se não souber ou não quiser responder, toque em "Não sei" ou "Prefiro não responder": a triagem continua do mesmo jeito.
          O resultado, com o que fazer agora, aparece logo depois da última pergunta.
        </p>
        <p style="margin-top:6px; font-size:13.5px; color:#5e5470;">
          Suas respostas ficam apenas na memória temporária da página, nunca são gravadas no aparelho nem enviadas ao servidor.
          Se um fator de risco alto for confirmado, a triagem exibe a orientação de emergência imediatamente.
        </p>
      `;
      return;
    }

    if (avaliacao.concluida && avaliacao.resultado) {
      const r = avaliacao.resultado;
      const ehAlto = avaliacao.nivel === "alto" || avaliacao.nivel === "alto_nao_descartado";
      const ehAtencao = avaliacao.nivel === "atencao";

      box.className = `fonar-result ${ehAlto ? "risco-alto" : ehAtencao ? "risco-medio" : ""}`;
      const tomBadge = ehAlto || ehAtencao ? "warm" : "good";

      box.innerHTML = `
        <span class="status ${tomBadge}">${r.rotulo}</span>
        <h2 style="margin-top:10px; font-size:20px;">${r.titulo}</h2>
        <p style="margin-top:8px; font-size:14px; line-height:1.65;">${r.orientacao}</p>
        ${
          r.como_pedir_medida_protetiva
            ? `<p style="margin-top:10px; font-size:13.5px; line-height:1.6;"><strong>Como pedir medida protetiva:</strong> ${r.como_pedir_medida_protetiva}</p>`
            : ""
        }
        <p style="margin-top:10px; font-size:13px; color:#554a68;">
          <strong>Aviso de limite:</strong> ${r.aviso_limite}
        </p>
        <div class="fonar-ligar" style="display:flex; flex-wrap:wrap; gap:10px; margin-top:16px;">
          <a href="tel:190" class="quick-exit">Ligar ${r.telefone_emergencia || "190"}: polícia, se houver perigo agora</a>
          <a href="tel:180" class="emergency-call">${r.telefone_orientacao || "Ligar 180: orientação e denúncia"}</a>
        </div>
        <p class="fonar-ambas" style="margin-top:8px; font-size:13px; color:#554a68;">As duas ligações são gratuitas e funcionam 24 horas.</p>
        <div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:12px;">
          <button type="button" class="secondary-button" id="fonar-ir-locais">Ver DEAMs 24h e Casa da Mulher Brasileira</button>
          <button type="button" class="ghost-button" id="fonar-reiniciar">Refazer avaliação de risco</button>
        </div>
      `;

      document.getElementById("fonar-ir-locais")?.addEventListener("click", () => irParaSecao("places"));
      document.getElementById("fonar-reiniciar")?.addEventListener("click", () => {
        respostasFonar = {};
        ordemRespostasFonar = [];
        renderizarFonar();
      });
    }
  }
}

// =========================================================================
// CHAT FLUTUANTE (DESIGN FIGMA + ALERTA 190 LOCAL + /JURIDICO)
// =========================================================================
function alternarChat(forcarEstado) {
  if (!chatWindow || !chatTrigger) return;
  const abrir = typeof forcarEstado === "boolean" ? forcarEstado : chatWindow.hidden;
  const focoNoChat = chatWindow.contains(document.activeElement);
  chatWindow.hidden = !abrir;
  // Com o chat aberto, o botão flutuante some: o único botão de fechar é o X do cabeçalho do chat.
  chatTrigger.hidden = abrir;
  chatTrigger.setAttribute("aria-expanded", String(abrir));
  // No celular, a página por trás fica parada enquanto o chat está aberto (CSS em styles.css).
  document.documentElement.classList.toggle("chat-aberto", abrir);
  if (abrir && campo) {
    campo.focus();
  } else if (!abrir && focoNoChat) {
    // O foco estava no chat (no X ou na caixa de texto, com Esc): volta ao botão que abre o chat.
    chatTrigger.focus();
  }
}

// Teclado do iPhone (#160): o Safari não encolhe a tela quando o teclado abre (ignora
// interactive-widget) e só desloca a parte visível, levando o cabeçalho e o topo do chat
// para fora. Aqui a parte visível vira --vv-topo e --vv-altura, e o CSS põe o cabeçalho e o
// chat dentro dela. Zoom do usuário (scale > 1) não conta como teclado.
function acompanharTeclado() {
  const vv = window.visualViewport;
  if (!vv) return;
  const raiz = document.documentElement;
  const teclado = vv.scale < 1.05 && window.innerHeight - vv.height > 150;
  raiz.classList.toggle("teclado-aberto", teclado);
  raiz.style.setProperty("--vv-topo", `${teclado ? vv.offsetTop : 0}px`);
  raiz.style.setProperty("--vv-altura", `${vv.height}px`);
}
window.visualViewport?.addEventListener("resize", acompanharTeclado);
window.visualViewport?.addEventListener("scroll", acompanharTeclado);

// Tela tremendo no celular: com o teclado aberto, arrastar o dedo rolava a página por trás do
// chat, o Safari deslocava a parte visível e o chat voltava ao lugar um quadro depois. O
// overflow: hidden não basta no iPhone, que ainda desloca a parte visível com o teclado aberto.
// Com o chat aberto no celular, o arrasto só passa quando as mensagens (ou o texto digitado)
// podem rolar na direção do dedo. Numa lista que não rola, ou que já chegou à ponta, o iPhone
// repassaria o gesto para a tela, e ela voltaria a tremer.
const telaDeCelular = window.matchMedia("(max-width: 720px)");
let ultimoToqueY = 0;

function podeRolar(elemento, dedoDescendo) {
  const sobra = elemento.scrollHeight - elemento.clientHeight;
  if (sobra <= 1) return false;
  // Dedo descendo puxa o conteúdo de volta ao começo; subindo, leva ao fim.
  return dedoDescendo ? elemento.scrollTop > 0 : elemento.scrollTop < sobra - 1;
}

document.addEventListener(
  "touchstart",
  (evento) => {
    ultimoToqueY = evento.touches[0]?.clientY ?? 0;
  },
  { passive: true },
);
document.addEventListener(
  "touchmove",
  (evento) => {
    if (!chatWindow || chatWindow.hidden || !telaDeCelular.matches) return;
    const y = evento.touches[0]?.clientY ?? ultimoToqueY;
    const dedoDescendo = y > ultimoToqueY;
    ultimoToqueY = y;
    const alvo = evento.target instanceof Element ? evento.target : null;
    const rolavel = alvo?.closest(".chat-messages, .chat-input textarea");
    if (rolavel && podeRolar(rolavel, dedoDescendo)) return;
    evento.preventDefault();
  },
  { passive: false },
);

chatTrigger?.addEventListener("click", () => alternarChat());
document.getElementById("chat-close")?.addEventListener("click", () => alternarChat(false));

document.querySelectorAll("[data-quick-msg]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const pergunta = btn.getAttribute("data-quick-msg");
    if (!pergunta) return;
    alternarChat(true);
    campo.value = pergunta;
    formulario.requestSubmit();
  });
});

function adicionar(classe, texto) {
  const item = document.createElement("li");
  item.className = `msg ${classe} msg--nova`;
  item.textContent = texto;
  lista.append(item);
  irParaOFim();
  return item;
}

// Resposta jurídica: o texto e, embaixo, a norma, o artigo e a data em que o texto da lei foi
// verificado. Sem link para o site da lei: abrir a página deixaria "Lei Maria da Penha" no
// histórico do navegador, visível para quem pegar o celular.
function animarTextoProgressivo(elemento, textoCompleto, aoTerminar) {
  const palavras = String(textoCompleto || "").split(/\s+/).filter(Boolean);
  if (palavras.length <= 3) {
    elemento.textContent = textoCompleto;
    if (aoTerminar) aoTerminar();
    return;
  }
  elemento.textContent = "";
  let idx = 0;
  const passo = Math.max(1, Math.ceil(palavras.length / 28));
  const timer = setInterval(() => {
    if (!elemento.isConnected) {
      clearInterval(timer);
      return;
    }
    idx = Math.min(palavras.length, idx + passo);
    elemento.textContent = palavras.slice(0, idx).join(" ");
    irParaOFim();
    if (idx >= palavras.length) {
      clearInterval(timer);
      elemento.textContent = textoCompleto;
      if (aoTerminar) aoTerminar();
    }
  }, 28);
}

function adicionarResposta({ resposta, citacoes = [] }) {
  const item = adicionar("msg--assistente", "");
  const texto = document.createElement("p");
  item.append(texto);

  animarTextoProgressivo(texto, resposta, () => {
    if (citacoes.length && item.isConnected) {
      const fontes = document.createElement("ul");
      fontes.className = "msg__fontes chat-fade-step";
      fontes.setAttribute("aria-label", "Fontes");
      for (const { citacao, data_acesso, trecho } of citacoes) {
        const fonte = document.createElement("li");
        fonte.textContent = `${citacao} · texto verificado em ${dataBrasileira(data_acesso)}`;
        if (trecho) {
          // #197: o texto do artigo fica recolhido, para não alongar a conversa.
          const detalhes = document.createElement("details");
          detalhes.className = "msg__trecho";
          const resumo = document.createElement("summary");
          resumo.textContent = "Ver o que a lei diz";
          const texto = document.createElement("p");
          texto.textContent = trecho;
          detalhes.append(resumo, texto);
          fonte.append(detalhes);
        }
        fontes.append(fonte);
      }
      item.append(fontes);
      irParaOFim();
    }
  });
  irParaOFim();
}

// "2026-11-03" -> "03/11/2026"
function dataBrasileira(iso) {
  const [ano, mes, dia] = String(iso).split("-");
  return dia && mes && ano ? `${dia}/${mes}/${ano}` : String(iso);
}

function esperar(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// Renderiza na conversa os blocos produzidos por Conversa.paraBlocos() (s4-orquestrador-agentes, tarefas 4.1 a 4.6)
function adicionarBlocosConversa(blocos) {
  if (!Array.isArray(blocos) || !lista) return;

  for (const bloco of blocos) {
    if (bloco.tipo === "alerta_190") {
      mostrarAlerta({ comContinuar: true, textoAlerta: bloco.texto });
      continue;
    }

    if (bloco.tipo === "linha_190") {
      mostrarLinha190(bloco.texto);
      continue;
    }

    if (bloco.tipo === "erro") {
      adicionar("msg--erro", bloco.texto);
      continue;
    }

    if (
      bloco.tipo === "resposta_com_fontes" ||
      bloco.tipo === "explicacao_beneficio" ||
      bloco.tipo === "fora_do_tema"
    ) {
      adicionarResposta({
        resposta: bloco.aviso ? `${bloco.texto} (${bloco.aviso})` : bloco.texto,
        citacoes: bloco.citacoes || [],
      });
      continue;
    }

    const item = adicionar("msg--assistente", "");
    const p = document.createElement("p");
    item.append(p);

    const textoBloco =
      bloco.tipo === "sugestoes" && Array.isArray(bloco.perguntas)
        ? "Outras perguntas identificadas na sua mensagem:"
        : bloco.texto || "";

    animarTextoProgressivo(p, textoBloco, () => {
      if (!item.isConnected) return;

      if (bloco.tipo === "cartao_beneficio" && Array.isArray(bloco.cartoes)) {
        bloco.cartoes.forEach((c, idx) => {
          const card = document.createElement("div");
          card.className = "chat-subcard";
          card.style.animationDelay = `${idx * 220}ms`;
          const motivosTexto = (c.motivos || []).join(" ");
          const faltaTexto = (c.falta || []).length ? ` O que falta: ${(c.falta || []).join(" ")}` : "";
          card.innerHTML = `
            <strong>${c.titulo} — ${c.situacao}</strong>
            <p style="margin:4px 0;">${motivosTexto}${faltaTexto}</p>
            <p style="margin:4px 0;"><strong>Onde solicitar:</strong> ${c.onde_pedir}</p>
            <small style="display:block; color:#5a4d72;">${c.norma}, ${c.artigo} · texto verificado em ${c.data} · ${c.aviso}</small>
          `;
          item.append(card);
        });
      }

      if (bloco.tipo === "rede_atendimento" && Array.isArray(bloco.servicos)) {
        if (bloco.texto_saude) {
          const pSaude = document.createElement("p");
          pSaude.className = "chat-fade-step";
          pSaude.style.cssText = "margin-top:6px; font-weight:600; color:#6d28d9;";
          pSaude.textContent = bloco.texto_saude;
          item.append(pSaude);
        }
        bloco.servicos.forEach((s, idx) => {
          const cardSrv = document.createElement("div");
          cardSrv.className = "chat-subcard";
          cardSrv.style.animationDelay = `${idx * 220}ms`;
          cardSrv.innerHTML = `
            <strong>${s.nome} (${s.ra})</strong><br>
            <span>${s.endereco} · Tel.: ${s.telefone}</span><br>
            <small>${s.horario} · Fonte: ${s.fonte || formatarFonteUrl(s.fonte_url)} · verificado em ${s.data_formatada} · ${s.recomendacao}</small>
          `;
          item.append(cardSrv);
        });
      }

      if (bloco.acao_destino && bloco.rotulo_acao) {
        const btnAcao = document.createElement("button");
        btnAcao.type = "button";
        btnAcao.className = "secondary-button chat-fade-step";
        const qtdItens = (bloco.cartoes || bloco.servicos || []).length;
        btnAcao.style.cssText = `margin-top:10px; font-size:12.5px; padding:7px 12px; animation-delay:${qtdItens * 220}ms;`;
        btnAcao.textContent = bloco.rotulo_acao;
        btnAcao.addEventListener("click", () => {
          alternarChat(false);
          irParaSecao(bloco.acao_destino);
        });
        item.append(btnAcao);
      }

      if (bloco.tipo === "sugestoes" && Array.isArray(bloco.perguntas)) {
        const divSug = document.createElement("div");
        divSug.className = "chat-fade-step";
        divSug.style.cssText = "display:flex; flex-wrap:wrap; gap:6px; margin-top:6px;";
        for (const perg of bloco.perguntas) {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "secondary-button";
          b.setAttribute("data-sugestao-conversa", "1");
          b.style.cssText = "font-size:12px; padding:6px 10px;";
          b.textContent = perg;
          b.addEventListener("click", async () => {
            if (pedidoAtual) return;
            adicionar("msg--usuaria", perg);
            botaoEnviar.disabled = true;
            await enviar(perg);
            botaoEnviar.disabled = false;
          });
          divSug.append(b);
        }
        item.append(divSug);
      }

      irParaOFim();
    });
  }
  irParaOFim();
}

function responderLocalComConversa(texto, opcoes = {}) {
  if (typeof Conversa !== "undefined" && typeof DadosRedeLilas !== "undefined" && DadosRedeLilas.respostaLocalOrquestrar) {
    const simulada = DadosRedeLilas.respostaLocalOrquestrar(texto);
    if (opcoes.alertaVisto) {
      simulada.risco_imediato = true;
      simulada.categoria_risco = "risco";
      simulada.alerta =
        "Você pode estar em perigo agora. Ligue 190 (Polícia Militar). Se a pessoa em perigo for outra, ligue 190 e informe o endereço dela. Para conversar com alguém, ligue 180. As duas ligações são gratuitas e funcionam 24 horas.";
    }
    const blocos = Conversa.paraBlocos(simulada, {
      regrasBeneficios: regrasDeBeneficios,
      perfil: perfilUsuario,
      servicos: servicosRedeDF,
      ajudando: modoAjudando,
      pergunta: texto,
    });
    adicionarBlocosConversa(blocos);
    return;
  }
  if (typeof DadosRedeLilas !== "undefined") {
    adicionarResposta(DadosRedeLilas.respostaLocalChat(texto));
  }
}

function irParaOFim() {
  if (lista) {
    lista.scrollTo({ top: lista.scrollHeight, behavior: "smooth" });
  }
}

// Linha persistente de 190 exibida acima da resposta quando a usuária tocou em "Continuar com minha pergunta".
function mostrarLinha190(textoAlerta) {
  alternarChat(true);
  const item = document.createElement("li");
  item.className = "msg msg--alerta msg--linha-190 msg--nova";
  // O role="alert" fica num div dentro do li: no próprio li, ele tiraria o item da lista.
  const aviso = document.createElement("div");
  aviso.setAttribute("role", "alert");

  const titulo = document.createElement("p");
  titulo.className = "alerta__titulo";
  titulo.textContent = textoAlerta || "Se estiver em perigo agora, ligue 190 imediatamente.";

  const ligar190 = document.createElement("a");
  ligar190.className = "alerta__ligar";
  ligar190.href = "tel:190";
  ligar190.textContent = "Ligar 190";

  const ligar180 = document.createElement("a");
  ligar180.className = "alerta__secundario";
  ligar180.href = "tel:180";
  ligar180.textContent = "Ligar 180 para conversar com alguém";

  aviso.append(titulo, ligar190, ligar180);
  // O texto do servidor já diz que as duas ligações são gratuitas; o título de reserva não diz
  // (revisão do PR #245).
  if (!titulo.textContent.includes("gratuitas")) {
    const ambas = document.createElement("p");
    ambas.className = "alerta__ambas";
    ambas.textContent = "As duas ligações são gratuitas e funcionam 24 horas.";
    aviso.append(ambas);
  }
  item.append(aviso);
  lista.append(item);
  irParaOFim();
}

// Alerta de 190: aparece na conversa, com o botão de ligar em destaque e "Continuar com minha pergunta".
function mostrarAlerta(opcoes = {}) {
  alternarChat(true);
  const item = document.createElement("li");
  item.className = "msg msg--alerta msg--nova";
  // O role="alert" fica num div dentro do li: no próprio li, ele tiraria o item da lista.
  const aviso = document.createElement("div");
  aviso.setAttribute("role", "alert");
  item.append(aviso);

  const titulo = document.createElement("p");
  titulo.className = "alerta__titulo";
  titulo.textContent = "Você pode estar em perigo agora.";

  const ligar190 = document.createElement("a");
  ligar190.className = "alerta__ligar";
  ligar190.href = "tel:190";
  ligar190.textContent = "Ligar 190";

  const outra = document.createElement("p");
  outra.textContent = "Se a pessoa em perigo for outra, ligue 190 e informe o endereço dela.";

  const ligar180 = document.createElement("a");
  ligar180.className = "alerta__secundario";
  ligar180.href = "tel:180";
  ligar180.textContent = "Ligar 180 para conversar com alguém";

  // Teste de usabilidade (#225, S01): com "gratuito, 24 horas" só no 180, parecia que o 190 não era.
  const ambas = document.createElement("p");
  ambas.className = "alerta__ambas";
  ambas.textContent = "As duas ligações são gratuitas e funcionam 24 horas.";

  aviso.append(titulo, ligar190, outra, ligar180, ambas);

  if (opcoes.comContinuar && textoAguardandoAlerta) {
    const btnContinuar = document.createElement("button");
    btnContinuar.type = "button";
    btnContinuar.className = "alerta__continuar";
    btnContinuar.setAttribute("data-continuar-pergunta", "1");
    btnContinuar.textContent = "Continuar com minha pergunta";
    btnContinuar.addEventListener("click", async () => {
      const pendente = textoAguardandoAlerta;
      textoAguardandoAlerta = "";
      btnContinuar.disabled = true;
      if (!pendente) return;
      botaoEnviar.disabled = true;
      await enviar(pendente, { alertaVisto: true });
      botaoEnviar.disabled = false;
    });
    aviso.append(btnContinuar);
  }

  lista.append(item);
  irParaOFim();
  ligar190.focus({ preventScroll: true });
}

// O CEP nunca sai do aparelho (s4-rede-atendimento, tarefa 3.3): ele é trocado por [CEP] antes do pedido.
function tirarCepDoTexto(texto) {
  if (typeof Rede !== "undefined" && typeof Rede.tirarCep === "function") return Rede.tirarCep(texto, faixasCepDF);
  // Sem web/rede.js, falha do lado seguro: toda sequência com formato de CEP sai do texto.
  return { texto: String(texto).replace(/\d{2}\.?\d{3}-?\d{3}/g, "[CEP]"), dentroDF: null };
}

async function enviar(texto, opcoes = {}) {
  const alertaVisto = Boolean(opcoes.alertaVisto);
  // Risco imediato primeiro, no próprio aparelho: funciona sem internet e não espera o servidor.
  // Sem o toque em "Continuar com minha pergunta", nenhuma requisição com o texto é enviada.
  if (!alertaVisto && regrasDeRisco && Risco.avaliar(regrasDeRisco, texto)) {
    textoAguardandoAlerta = texto;
    mostrarAlerta({ comContinuar: true });
    return true;
  }
  // Depois da checagem de risco, que usa o texto original: daqui em diante só vale o texto sem CEP.
  const semCep = tirarCepDoTexto(texto);
  if (semCep.dentroDF === false) adicionar("msg--assistente", TEXTOS.cepForaDoDF);
  if (!navigator.onLine) {
    adicionar("msg--erro", TEXTOS.semInternet);
    responderLocalComConversa(texto, { alertaVisto });
    return false;
  }

  const corpoPedido = Conversa.montarPedido(semCep.texto, {
    alerta_visto: alertaVisto,
    ajudando: modoAjudando,
  });

  const controle = new AbortController();
  pedidoAtual = controle;
  const inicioMs = Date.now();
  const limite = setTimeout(() => controle.abort("tempo"), TEMPO_LIMITE_MS);
  await esperar(180);
  const pensando = adicionar("msg--pensando", TEXTOS.pensando);

  try {
    const resposta = await fetch(ROTA, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpoPedido),
      cache: "no-store",
      signal: controle.signal,
    });
    const dados = await resposta.json().catch(() => ({}));
    // O servidor checa de novo (protege contra uma versão antiga desta tela): sem agente, exibe só o alerta.
    if (dados.risco_imediato && !dados.agente) {
      pensando.remove();
      textoAguardandoAlerta = texto;
      mostrarAlerta({ comContinuar: true, textoAlerta: dados.alerta });
      return true;
    }
    // Mantém o indicador "Escrevendo resposta…" visível por ~1,1 s e faz transição suave antes de revelar a resposta
    const decorrido = Date.now() - inicioMs;
    if (decorrido < 1100) {
      await esperar(1100 - decorrido);
    }
    pensando.classList.add("msg--saindo");
    await esperar(180);
    pensando.remove();
    if (pedidoAtual !== controle) return false;
    if (!resposta.ok) {
      if (resposta.status === 503 && typeof Conversa !== "undefined") {
        responderLocalComConversa(texto, { alertaVisto });
      } else {
        adicionar("msg--erro", dados.erro || TEXTOS.falha);
      }
      return false;
    }
    sugestoesConversa = Array.isArray(dados.outras_perguntas) ? dados.outras_perguntas.slice(0, 2) : [];
    const blocos = Conversa.paraBlocos(dados, {
      regrasBeneficios: regrasDeBeneficios,
      perfil: perfilUsuario,
      servicos: servicosRedeDF,
      ajudando: modoAjudando,
      pergunta: texto,
    });
    adicionarBlocosConversa(blocos);
    return true;
  } catch (_erro) {
    pensando.remove();
    if (pedidoAtual !== controle) return false;
    const porTempo = controle.signal.aborted && controle.signal.reason === "tempo";
    adicionar("msg--erro", porTempo ? TEXTOS.demorou : navigator.onLine ? TEXTOS.falha : TEXTOS.semInternet);
    return false;
  } finally {
    clearTimeout(limite);
    if (pedidoAtual === controle) pedidoAtual = null;
  }
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const texto = campo.value.trim();
  if (!texto || pedidoAtual) return;

  adicionar("msg--usuaria", texto);
  campo.value = "";
  ajustarAltura();
  botaoEnviar.disabled = true;
  await enviar(texto);
  botaoEnviar.disabled = false;
});

// Enter envia; Shift+Enter quebra a linha.
campo.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
    evento.preventDefault();
    formulario.requestSubmit();
  }
});

function ajustarAltura() {
  campo.style.height = "auto";
  campo.style.height = `${campo.scrollHeight + 2}px`;
}
campo.addEventListener("input", ajustarAltura);

function atualizarConexao() {
  aviso.hidden = navigator.onLine;
  atualizarBotaoMicrofone();
}
window.addEventListener("online", atualizarConexao);
window.addEventListener("offline", atualizarConexao);
atualizarConexao();

// =========================================================================
// PERGUNTA POR ÁUDIO (s5-entrada-audio, tarefa 3.2)
// O áudio vai só ao servidor da aplicação (POST /transcrever), que devolve o texto e não guarda nada.
// A regra de risco roda sobre o texto assim que ele chega: com risco, o 190 aparece na hora e nada vai
// ao /orquestrar sem o toque em "Continuar com minha pergunta"; sem risco, o texto vai para a caixa.
// =========================================================================
function tratarTranscricao(texto) {
  const decisao = Gravacao.decidir(regrasDeRisco, texto);
  if (decisao.acao === "vazio") {
    adicionar("msg--erro", Gravacao.TEXTOS.vazio);
    return decisao.acao;
  }
  if (decisao.acao === "alerta") {
    // Mesmo fluxo do texto digitado com risco: nenhuma requisição com o texto sem o toque.
    adicionar("msg--usuaria", decisao.texto);
    textoAguardandoAlerta = decisao.texto;
    mostrarAlerta({ comContinuar: true });
    return decisao.acao;
  }
  // Sem risco: a usuária confere e corrige antes de enviar; enviar() roda a regra de novo.
  campo.value = decisao.texto;
  ajustarAltura();
  campo.focus();
  return decisao.acao;
}

async function receberAudio(blob, tipo) {
  alternarChat(true);
  botaoEnviar.disabled = true;
  const transcrevendo = adicionar("msg--pensando", TEXTOS.transcrevendo);
  let resultado = null;
  try {
    resultado = await Gravacao.transcrever(blob, tipo);
  } finally {
    transcrevendo.remove();
    botaoEnviar.disabled = false;
    atualizarBotaoMicrofone();
  }
  // null: a saída rápida ou "apagar conversa" cancelou a transcrição; nada é exibido.
  if (!resultado) return;
  if (!resultado.ok) {
    adicionar("msg--erro", resultado.mensagem);
    return;
  }
  tratarTranscricao(resultado.texto);
}

function atualizarBotaoMicrofone() {
  if (!botaoMicrofone) return;
  if (typeof Gravacao === "undefined" || !Gravacao.suportado({ navigator, MediaRecorder: window.MediaRecorder || null })) {
    // Navegador sem microfone ou sem gravador: o botão nem aparece.
    botaoMicrofone.hidden = true;
    return;
  }
  const gravando = Gravacao.gravando();
  botaoMicrofone.hidden = false;
  botaoMicrofone.disabled = !gravando && !navigator.onLine;
  botaoMicrofone.title = navigator.onLine ? "" : Gravacao.TEXTOS.semInternet;
  botaoMicrofone.setAttribute("aria-pressed", String(gravando));
  botaoMicrofone.setAttribute(
    "aria-label",
    gravando ? "Parar e enviar o áudio" : navigator.onLine ? "Gravar pergunta por áudio (até 30 segundos)" : Gravacao.TEXTOS.semInternet
  );
  if (iconeMicrofone) iconeMicrofone.innerHTML = gravando ? ICONES.stop : ICONES.mic;
  if (contagemMicrofone && !gravando) {
    contagemMicrofone.hidden = true;
    contagemMicrofone.textContent = "";
  }
}

botaoMicrofone?.addEventListener("click", () => {
  if (Gravacao.gravando()) {
    Gravacao.parar();
    return;
  }
  if (pedidoAtual) return;
  // Único lugar que pede o microfone: dentro do toque no botão.
  Gravacao.iniciar({
    aoContar: (segundos) => {
      contagemMicrofone.hidden = false;
      contagemMicrofone.textContent = `${segundos} s`;
    },
    aoParar: (blob, tipo) => {
      atualizarBotaoMicrofone();
      receberAudio(blob, tipo);
    },
    aoErro: (mensagem) => {
      atualizarBotaoMicrofone();
      alternarChat(true);
      adicionar("msg--erro", mensagem);
    },
  }).then(atualizarBotaoMicrofone);
});

// =========================================================================
// MENU MOBILE E EVENTOS GERAIS DA INTERFACE
// =========================================================================
const sidebarEl = document.getElementById("sidebar");
const backdropEl = document.getElementById("sidebar-backdrop");

function abrirMenuMobile() {
  sidebarEl?.classList.add("sidebar-open");
  if (backdropEl) backdropEl.hidden = false;
}

function fecharMenuMobile() {
  sidebarEl?.classList.remove("sidebar-open");
  if (backdropEl) backdropEl.hidden = true;
}

document.getElementById("abrir-menu")?.addEventListener("click", abrirMenuMobile);
backdropEl?.addEventListener("click", fecharMenuMobile);

document.querySelectorAll("[data-nav]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const destino = btn.getAttribute("data-nav");
    if (destino === "screening") destinoAposPerfil = "benefits";
    if (destino) irParaSecao(destino);
  });
});

document.querySelectorAll("[data-block]").forEach((card) => {
  card.addEventListener("click", () => {
    const bloco = card.getAttribute("data-block");
    if (bloco) irParaSecao(bloco);
  });
});

document.querySelectorAll("[data-edit-profile]").forEach((btn) => {
  btn.addEventListener("click", () => {
    destinoAposPerfil = btn.getAttribute("data-edit-profile") || "benefits";
    etapaAtualWizard = 0;
    secaoAtual = "screening";
    irParaSecao("screening");
  });
});

document.getElementById("btn-hero-triagem")?.addEventListener("click", () => {
  const completo = typeof Perfil !== "undefined" && Perfil.completo(perfilUsuario);
  destinoAposPerfil = "benefits";
  irParaSecao(completo ? "benefits" : "screening");
});

document.getElementById("banner-btn-acao")?.addEventListener("click", () => {
  destinoAposPerfil = "benefits";
  secaoAtual = "screening";
  document.querySelectorAll(".page-section").forEach((s) => (s.hidden = s.id !== "sec-screening"));
  renderizarWizard();
  window.scrollTo({ top: 0, behavior: "smooth" });
});

// Inicialização
aplicarIcones();
atualizarStatusPerfilUI();

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("/sw.js")
      .then((reg) => {
        reg.update();
        reg.addEventListener("updatefound", () => {
          const novo = reg.installing;
          if (!novo) return;
          novo.addEventListener("statechange", () => {
            if (novo.state === "activated" && navigator.serviceWorker.controller) {
              window.location.reload();
            }
          });
        });
      })
      .catch(() => {});
  });
}
