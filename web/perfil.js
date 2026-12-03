// Gerenciador do perfil local da usuária (salvo apenas no localStorage do navegador).
// Nenhum dado do perfil é enviado automaticamente ao servidor; o nome da chave é neutro.
"use strict";

var Perfil = (function () {
  var CHAVE = "anotacoes_preferencias_v1";
  var NAO_INFORMADO = "prefiro_nao_informar";

  var CAMPOS = [
    "ra",
    "moradia",
    "renda",
    "pessoas_casa",
    "filhos",
    "idade",
    "estado_civil",
    "cadunico",
    "inss",
    "medida_protetiva",
    "deficiencia",
    "boletim_ocorrencia",
    "acompanhamento_psicossocial",
  ];

  // Campos obrigatórios na spec de privacidade-seguranca (s3-frontend-e-perfil)
  var CAMPOS_SPEC = [
    "ra",
    "renda",
    "pessoas_casa",
    "cadunico",
    "inss",
    "filhos",
    "medida_protetiva",
    "idade",
    "estado_civil",
  ];

  function vazio() {
    return {
      ra: "",
      moradia: "",
      renda: "",
      pessoas_casa: "",
      filhos: "",
      idade: "",
      estado_civil: "",
      cadunico: "",
      inss: "",
      medida_protetiva: "",
      deficiencia: "",
      boletim_ocorrencia: "",
      acompanhamento_psicossocial: "",
    };
  }

  function ehNaoInformado(valor) {
    if (valor === null || valor === undefined) return false;
    var limpo = String(valor).trim().toLowerCase();
    return (
      limpo === "prefiro_nao_informar" ||
      limpo === "prefiro não informar" ||
      limpo === "prefiro nao informar"
    );
  }

  function normalizarCampo(valor) {
    if (valor === null || valor === undefined) return "";
    return String(valor).trim();
  }

  // Faixas de CEP do DF da Busca Faixa de CEP dos Correios: as mesmas de dados/cep_ra_df.csv
  // (tests/test_perfil.py confere). Ficam aqui porque a conversão do perfil antigo roda ao ler o
  // perfil, antes de a tabela chegar do servidor.
  var FAIXAS_CEP_DF = [
    [70000000, 72799999],
    [73000000, 73699999],
  ];

  // Perfil antigo com CEP no lugar da RA (o formulário deixou de pedir CEP em 01/12/2026, s6-ajustes-perfil):
  // CEP do DF vira "sem RA"; CEP de fora vira "Moro fora do Distrito Federal". O CEP não é guardado.
  function raSemCep(valor) {
    var digitos = String(valor || "").replace(/\D/g, "");
    if (!/^\d{2}\.?\d{3}-?\d{3}$/.test(String(valor || "").trim()) || digitos.length !== 8) return valor;
    var numero = Number(digitos);
    for (var i = 0; i < FAIXAS_CEP_DF.length; i++) {
      if (numero >= FAIXAS_CEP_DF[i][0] && numero <= FAIXAS_CEP_DF[i][1]) return "";
    }
    return "Moro fora do Distrito Federal";
  }

  // Converte opções antigas (de 10 etapas) para o formato atual de 13 etapas, sem perder dados
  // nem inventar respostas quando a opção antiga era ambígua.
  function migrarPerfilAntigo(dados) {
    if (!dados || typeof dados !== "object") return dados;
    var copia = {};
    var chaves = Object.keys(dados);
    for (var i = 0; i < chaves.length; i++) {
      copia[chaves[i]] = dados[chaves[i]];
    }

    if (copia.ra) {
      copia.ra = raSemCep(copia.ra);
    }

    if (copia.filhos === "Sim, filho(a) ou dependente com deficiência") {
      if (!copia.deficiencia) {
        copia.deficiencia = "Sim, um(a) dependente tem deficiência";
      }
      copia.filhos = "Prefiro não informar";
    }

    if (copia.medida_protetiva === "Já pedi medida protetiva ou fiz Boletim de Ocorrência") {
      // Opção antiga ambígua: medida fica como aguardando decisão e BO permanece não informado
      copia.medida_protetiva = "Já pedi medida protetiva e aguardo decisão";
    } else if (copia.medida_protetiva === "Ainda não fiz BO nem pedi medida protetiva") {
      copia.medida_protetiva = "Não pedi medida protetiva";
      if (!copia.boletim_ocorrencia) {
        copia.boletim_ocorrencia = "Não";
      }
    }

    return copia;
  }

  function ler(storage) {
    var s = storage || armazenamento();
    if (!s) return vazio();
    try {
      var bruto = s.getItem(CHAVE);
      if (!bruto) return vazio();
      var lido = JSON.parse(bruto);
      if (!lido || typeof lido !== "object") return vazio();
      var base = vazio();
      for (var i = 0; i < CAMPOS.length; i++) {
        var campo = CAMPOS[i];
        if (lido[campo] !== undefined && lido[campo] !== null) {
          base[campo] = normalizarCampo(lido[campo]);
        }
      }
      var migrado = migrarPerfilAntigo(base);
      // Um CEP antigo sai do armazenamento já na leitura, sem esperar a próxima resposta do formulário.
      if (migrado.ra !== base.ra) {
        s.setItem(CHAVE, JSON.stringify(migrado));
      }
      return migrado;
    } catch (_e) {
      return vazio();
    }
  }

  function salvar(dados, storage) {
    var s = storage || armazenamento();
    var limpo = vazio();
    if (dados && typeof dados === "object") {
      for (var i = 0; i < CAMPOS.length; i++) {
        var campo = CAMPOS[i];
        if (dados[campo] !== undefined && dados[campo] !== null) {
          limpo[campo] = normalizarCampo(dados[campo]);
        }
      }
      // Se moradia não foi passada mas os 9 campos da spec foram, preenche como não informado
      if (!limpo.moradia && completoSpec(limpo)) {
        limpo.moradia = "Prefiro não informar";
      }
    }
    if (s) {
      try {
        s.setItem(CHAVE, JSON.stringify(limpo));
      } catch (_e) {}
    }
    return limpo;
  }

  // Apaga somente a chave do perfil no localStorage (não mexe no cache do Service Worker).
  // Com os cookies bloqueados, só acessar `localStorage` já lança SecurityError (revisão do PR #212).
  // Fora do try, o erro parava o app.js ao carregar, e com ele o alerta de 190.
  function armazenamento() {
    try {
      return typeof localStorage !== "undefined" ? localStorage : null;
    } catch (_e) {
      return null;
    }
  }

  // Confere se o navegador deixa guardar algo (#195). Com "Bloquear Todos os Cookies" no Safari, ou com o
  // armazenamento cheio, o setItem falha, e salvar() engoliria o erro sem a usuária saber.
  function podeSalvar(storage) {
    var s = storage || armazenamento();
    if (!s) return false;
    var teste = CHAVE + "_teste";
    try {
      s.setItem(teste, "1");
      var ok = s.getItem(teste) === "1";
      s.removeItem(teste);
      return ok;
    } catch (_e) {
      return false;
    }
  }

  function apagar(storage) {
    var s = storage || armazenamento();
    if (s) {
      try {
        s.removeItem(CHAVE);
      } catch (_e) {}
    }
    return vazio();
  }

  function completoSpec(dados) {
    if (!dados || typeof dados !== "object") return false;
    for (var i = 0; i < CAMPOS_SPEC.length; i++) {
      var valor = dados[CAMPOS_SPEC[i]];
      if (valor === undefined || valor === null || String(valor).trim() === "") {
        return false;
      }
    }
    return true;
  }

  // Considera respondido quando todos os campos obrigatórios têm valor (inclusive "Prefiro não informar").
  function completo(dados) {
    return completoSpec(dados);
  }

  // Conta quantos campos do wizard já foram respondidos (0 a 10).
  function progresso(dados) {
    if (!dados || typeof dados !== "object") return 0;
    var respondidos = 0;
    for (var i = 0; i < CAMPOS.length; i++) {
      var valor = dados[CAMPOS[i]];
      if (valor !== undefined && valor !== null && String(valor).trim() !== "") {
        respondidos++;
      }
    }
    return respondidos;
  }

  // Devolve o valor útil do campo, ou null quando está vazio ou marcado como "Prefiro não informar"
  // (garante o requisito da spec: nenhum valor é inventado quando a usuária prefere não informar).
  function valorUtil(dados, campo) {
    if (!dados || typeof dados !== "object") return null;
    var bruto = dados[campo];
    if (bruto === undefined || bruto === null) return null;
    var texto = String(bruto).trim();
    if (!texto || ehNaoInformado(texto)) return null;
    return texto;
  }

  // Renda digitada no formulário, em reais inteiros, ou null se não der para entender o valor.
  // O ponto só vale como separador de milhar: "1.5" é "1.500" pela metade, não R$ 1,50.
  function valorDaRenda(texto) {
    var limpo = String(texto || "").replace(/R\$/i, "").trim();
    if (!/^(\d+|\d{1,3}(\.\d{3})+)(,\d{0,2})?$/.test(limpo)) return null;
    return Number(limpo.split(",")[0].replace(/\./g, ""));
  }

  // Valor digitado numa etapa com campo próprio (renda ou número de pessoas), ou null se não for válido.
  function valorDigitado(campo, texto) {
    if (campo === "renda") return valorDaRenda(texto);
    var limpo = String(texto || "").trim();
    return /^[1-9]\d?$/.test(limpo) ? Number(limpo) : null;
  }

  // A renda como aparece na tela: a faixa marcada ou o valor digitado.
  function textoDaRenda(renda) {
    var texto = normalizarCampo(renda);
    if (!/^\d+$/.test(texto)) return texto;
    return "cerca de R$ " + texto.replace(/\B(?=(\d{3})+$)/g, ".");
  }

  // Converte o perfil salvo (com rótulos amigáveis ou valores diretos) para o formato numérico/booleano
  // esperado pelo módulo oficial Beneficios.avaliar(REGRAS, entrada, especificas).
  function paraAvaliacaoBeneficios(dados) {
    var p = migrarPerfilAntigo(dados || {});

    // 1. Localização / RA
    var raUtil = valorUtil(p, "ra");
    var localizacao = raUtil ? raUtil : NAO_INFORMADO;
    if (raUtil === "Moro fora do Distrito Federal") {
      localizacao = "fora_df";
    }

    // 2. Renda familiar total aproximada (sem o agressor)
    var rendaBruta = valorUtil(p, "renda");
    var rendaTotal = NAO_INFORMADO;
    var rendaMinima = NAO_INFORMADO;
    if (rendaBruta !== null) {
      // Menor e maior renda de cada faixa. Beneficios.avaliar só decide quando as duas dão o mesmo resultado (#217).
      var mapaRenda = {
        "Sem renda no momento": [0, 0],
        "Até R$ 218 por mês": [0, 218],
        "Até R$ 600 por mês": [0, 600],
        "De R$ 601 a R$ 1.621 (até 1 salário mínimo)": [601, 1621],
        "De R$ 1.622 a R$ 3.242 (até 2 salários mínimos)": [1622, 3242],
        // O maior valor fica acima de qualquer limite legal para nunca aprovar renda alta por engano
        "Acima de 2 salários mínimos": [3242.01, 100000],
      };
      if (mapaRenda[rendaBruta] !== undefined) {
        rendaMinima = mapaRenda[rendaBruta][0];
        rendaTotal = mapaRenda[rendaBruta][1];
      } else {
        var numRenda = Number(String(rendaBruta).replace(",", "."));
        rendaTotal = isFinite(numRenda) ? numRenda : NAO_INFORMADO;
        rendaMinima = rendaTotal;
      }
    }

    // 3. Número de pessoas na casa (sem o agressor)
    var pessoasBruto = valorUtil(p, "pessoas_casa");
    var numeroPessoas = NAO_INFORMADO;
    var pessoasMaximo = NAO_INFORMADO;
    if (pessoasBruto !== null) {
      var matchPessoas = String(pessoasBruto).match(/\d+/);
      if (matchPessoas) {
        numeroPessoas = Number(matchPessoas[0]);
        // "5 ou mais pessoas" não tem limite: 100 fica acima de qualquer casa (#217).
        pessoasMaximo = pessoasBruto.indexOf("ou mais") >= 0 ? 100 : numeroPessoas;
      }
    }

    // 4. CadÚnico (mapeamento explícito de cada opção, sem depender de prefixo "sim"/"não")
    var cadBruto = valorUtil(p, "cadunico");
    var cadunico = NAO_INFORMADO;
    if (cadBruto !== null) {
      var mapaCadunico = {
        "Sim, está atualizado (nos últimos 2 anos)": true,
        "Sim, mas está desatualizado ou inclui o agressor": false,
        "Não tenho inscrição no CadÚnico": false,
        "Não sei se tenho": NAO_INFORMADO,
        sim: true,
        true: true,
        nao: false,
        "não": false,
        false: false,
      };
      var chaveCad = mapaCadunico[cadBruto] !== undefined ? cadBruto : cadBruto.toLowerCase();
      if (mapaCadunico[chaveCad] !== undefined) {
        cadunico = mapaCadunico[chaveCad];
      }
    }

    // 5. Idade
    var idadeBruta = valorUtil(p, "idade");
    var idade = NAO_INFORMADO;
    if (idadeBruta !== null) {
      var mapaIdade = {
        "18 a 29 anos": 25,
        "30 a 59 anos": 40,
        "60 a 64 anos": 62,
        "65 anos ou mais": 65,
      };
      if (mapaIdade[idadeBruta] !== undefined) {
        idade = mapaIdade[idadeBruta];
      } else {
        var numIdade = Number(idadeBruta);
        if (isFinite(numIdade) && numIdade > 0) idade = numIdade;
      }
    }

    // 6. Medida protetiva (mapeamento explícito de opções atuais e antigas)
    var mpuBruta = valorUtil(p, "medida_protetiva");
    var medidaProtetiva = NAO_INFORMADO;
    if (mpuBruta !== null) {
      var mapaMedida = {
        "Sim, já tenho medida protetiva concedida pelo juiz": true,
        "Já pedi medida protetiva e aguardo decisão": false,
        "Não pedi medida protetiva": false,
        "Já pedi medida protetiva ou fiz Boletim de Ocorrência": false,
        "Ainda não fiz BO nem pedi medida protetiva": false,
        sim: true,
        true: true,
        nao: false,
        "não": false,
        false: false,
      };
      var chaveMpu = mapaMedida[mpuBruta] !== undefined ? mpuBruta : mpuBruta.toLowerCase();
      if (mapaMedida[chaveMpu] !== undefined) {
        medidaProtetiva = mapaMedida[chaveMpu];
      }
    }

    // 7. Deficiência (etapa própria no formulário)
    var defBruta = valorUtil(p, "deficiencia");
    var deficiencia = NAO_INFORMADO;
    if (defBruta !== null) {
      var mapaDeficiencia = {
        "Sim, eu tenho deficiência": true,
        "Sim, um(a) dependente tem deficiência": true,
        "Não": false,
        sim: true,
        true: true,
        nao: false,
        "não": false,
        false: false,
      };
      var chaveDef = mapaDeficiencia[defBruta] !== undefined ? defBruta : defBruta.toLowerCase();
      if (mapaDeficiencia[chaveDef] !== undefined) {
        deficiencia = mapaDeficiencia[chaveDef];
      }
    }

    // 8. Boletim de Ocorrência
    var boBruto = valorUtil(p, "boletim_ocorrencia");
    var boletimOcorrencia = NAO_INFORMADO;
    if (boBruto !== null) {
      var mapaSimNao = {
        Sim: true,
        "Não": false,
        sim: true,
        true: true,
        nao: false,
        "não": false,
        false: false,
      };
      var chaveBo = mapaSimNao[boBruto] !== undefined ? boBruto : boBruto.toLowerCase();
      if (mapaSimNao[chaveBo] !== undefined) {
        boletimOcorrencia = mapaSimNao[chaveBo];
      }
    }

    // 9. Acompanhamento psicossocial
    var acompBruto = valorUtil(p, "acompanhamento_psicossocial");
    var acompanhamento = NAO_INFORMADO;
    if (acompBruto !== null) {
      var mapaAcomp = {
        Sim: true,
        "Não": false,
        sim: true,
        true: true,
        nao: false,
        "não": false,
        false: false,
      };
      var chaveAcomp = mapaAcomp[acompBruto] !== undefined ? acompBruto : acompBruto.toLowerCase();
      if (mapaAcomp[chaveAcomp] !== undefined) {
        acompanhamento = mapaAcomp[chaveAcomp];
      }
    }

    // 10. Necessidade de moradia (derivada de `moradia` ou informada diretamente)
    var necessidadeMoradia = NAO_INFORMADO;
    var necDireta = valorUtil(p, "necessidade_moradia");
    if (necDireta !== null) {
      var necLower = necDireta.toLowerCase();
      if (necLower === "sim" || necLower === "true") necessidadeMoradia = true;
      else if (necLower === "nao" || necLower === "não" || necLower === "false") necessidadeMoradia = false;
    } else {
      var moradiaBruta = valorUtil(p, "moradia");
      if (moradiaBruta !== null) {
        if (
          moradiaBruta.indexOf("Preciso sair") === 0 ||
          moradiaBruta.indexOf("Já saí") === 0 ||
          moradiaBruta.indexOf("Moro em imóvel alugado") === 0
        ) {
          necessidadeMoradia = true;
        } else if (moradiaBruta.indexOf("Moro em imóvel próprio") === 0) {
          necessidadeMoradia = false;
        }
      }
    }

    return {
      ra: localizacao,
      localizacao: localizacao,
      renda_total: rendaTotal,
      renda_minima: rendaMinima,
      numero_pessoas: numeroPessoas,
      pessoas_maximo: pessoasMaximo,
      cadunico: cadunico,
      idade: idade,
      medida_protetiva: medidaProtetiva,
      deficiencia: deficiencia,
      boletim_ocorrencia: boletimOcorrencia,
      acompanhamento_psicossocial: acompanhamento,
      necessidade_moradia: necessidadeMoradia,
    };
  }

  return {
    CHAVE: CHAVE,
    NAO_INFORMADO: NAO_INFORMADO,
    CAMPOS: CAMPOS,
    CAMPOS_SPEC: CAMPOS_SPEC,
    vazio: vazio,
    ehNaoInformado: ehNaoInformado,
    valorUtil: valorUtil,
    ler: ler,
    salvar: salvar,
    apagar: apagar,
    podeSalvar: podeSalvar,
    valorDigitado: valorDigitado,
    textoDaRenda: textoDaRenda,
    completo: completo,
    progresso: progresso,
    paraAvaliacaoBeneficios: paraAvaliacaoBeneficios,
  };
})();
