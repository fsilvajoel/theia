/**
 * Cria o Google Forms "Pesquisa de campo Téia" com ramificação por seção.
 * Como usar: script.google.com > Novo projeto > apague o código > cole este arquivo >
 * Salvar > Executar (função criarFormTeia) > autorize com sua conta.
 * Os links do form e da planilha aparecem no "Registro de execução".
 */
function criarFormTeia() {
  var form = FormApp.create('Chama a Téia: 2 minutinhos pra me ajudar?');
  form.setDescription('Oi! Estou criando a Téia, uma assistente no WhatsApp que lembra, cobra sem culpa e ajuda a organizar a rotina de quem esquece coisas ou se desorganiza. Quero ouvir gente real antes de lançar. São de 9 a 10 perguntas rápidas, leva menos de 2 minutos e é anônimo: não pedimos nome nem e-mail. Não existe resposta certa. Obrigado!');
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setAllowResponseEdits(false);
  form.setProgressBar(true);
  form.setShowLinkToRespondAgain(true);
  form.setConfirmationMessage('Valeu demais! Sua resposta ajuda a construir a Téia. Se deixou seu WhatsApp, você receberá só o convite do teste grátis.');

  var precoPessoal = ['R$ 0 (só usaria de graça)', 'R$ 9,90/mês', 'R$ 19,90/mês', 'R$ 29,90/mês', 'Anual: 12x de R$ 16,58', 'Mais de R$ 29,90/mês'];

  // ---------- SEÇÃO 1: Triagem ----------
  var q11 = form.addMultipleChoiceItem().setTitle('Qual frase combina mais com você hoje?').setRequired(true);

  // ---------- SEÇÃO 2: Uso pessoal ----------
  var s2 = form.addPageBreakItem().setTitle('Sobre o seu dia a dia');
  form.addScaleItem().setTitle('Em geral, "eu me considero alguém que esquece coisas ou procrastina".')
    .setBounds(1, 5).setLabels('Nada a ver comigo', 'Tudo a ver comigo').setRequired(true);
  mc(form, 'Da última vez que você esqueceu algo importante, o que aconteceu?',
    ['Deixei pra lá / perdi o prazo', 'Corri e resolvi em cima da hora', 'Só lembrei depois e criei um alarme ou anotação', 'Alguém me lembrou', 'Não lembro de ter esquecido nada importante']);
  cb(form, 'O que você usa hoje para não esquecer das coisas? (marque todas)',
    ['Alarme do celular', 'Agenda (Google, papel etc.)', 'App de tarefas (Tiimo, Todoist, Notion etc.)', 'Anoto no WhatsApp para mim mesmo(a)', 'Peço para alguém me lembrar', 'Nada, confio na memória']);
  mc(form, 'Se a Téia lembrasse e cobrasse você no WhatsApp, quanto você pagaria por mês?', precoPessoal);

  // ---------- SEÇÃO 3: Aluno / concurseiro ----------
  var s3 = form.addPageBreakItem().setTitle('Sobre quem te acompanha');
  mc(form, 'Quem te acompanha hoje?',
    ['Personal trainer', 'Mentor ou professor de concurso', 'Nutricionista', 'Professor de idioma ou outro curso', 'Outro profissional', 'Ninguém ainda, mas eu queria']);
  mc(form, 'Na última semana, quantas vezes você deixou de fazer algo combinado (treino, estudo, dieta, tarefa)?',
    ['Nenhuma', '1 vez', '2 a 3 vezes', '4 ou mais vezes']);
  cb(form, 'Como você é lembrado(a) da sua rotina hoje? (marque todas)',
    ['Alarme do celular', 'Agenda ou app', 'Anoto no WhatsApp para mim mesmo(a)', 'Meu profissional me manda mensagem', 'Ninguém, me viro sozinho(a)']);
  mc(form, 'Se a Téia lembrasse e cobrasse sua rotina no WhatsApp (com seu profissional recebendo o retorno), quanto você pagaria por mês?',
    ['R$ 0 (só se meu profissional oferecer)', 'R$ 9,90/mês', 'R$ 19,90/mês', 'R$ 29,90/mês', 'Anual: 12x de R$ 16,58', 'Mais de R$ 29,90/mês']);

  // ---------- SEÇÃO 4: Profissional ----------
  var s4 = form.addPageBreakItem().setTitle('Sobre o seu trabalho com alunos');
  mc(form, 'Com o que você trabalha?',
    ['Personal trainer', 'Mentor ou professor de concurso', 'Nutricionista', 'Professor de idioma ou outro curso', 'Outro (psicólogo, coach, fisio etc.)']);
  mc(form, 'Quantos alunos/clientes ativos você tem hoje?', ['1 a 5', '6 a 15', '16 a 40', 'Mais de 40']);
  mc(form, 'Quanto tempo por semana você gasta mandando mensagem no WhatsApp para lembrar ou cobrar aluno?',
    ['Não cobro', 'Menos de 1 hora', '1 a 3 horas', '3 a 6 horas', 'Mais de 6 horas']);
  mc(form, 'Você testaria a Téia (lembra e cobra o aluno pela rotina que você define, e avisa você de quem está sumindo) com alguns dos seus alunos?',
    ['Sim, já nesta semana', 'Talvez, preciso saber mais', 'Não']);
  mc(form, 'Quanto você pagaria por mês por isso? (apps de personal costumam custar R$ 40 a R$ 100/mês no plano ilimitado)',
    ['R$ 0', 'Até R$ 39/mês', 'R$ 40 a R$ 59/mês', 'R$ 60 a R$ 100/mês', 'Mais de R$ 100/mês', 'Prefiro pagar por aluno (R$ 5 a R$ 10 por aluno/mês)']);

  // ---------- SEÇÃO 5: Adesão (todos) ----------
  var s5 = form.addPageBreakItem().setTitle('Última etapa');
  form.addScaleItem().setTitle('Se a Téia estivesse disponível amanhã, qual a chance de você usar (ou indicar para seus alunos, se for profissional)?')
    .setBounds(1, 5).setLabels('Nenhuma', 'Com certeza').setRequired(true);
  mc(form, 'Vai rolar o "Desafio 21 dias de 2027 com a Téia": grátis, começa em 02/01/2027, vagas limitadas. Você teria interesse?', ['Sim', 'Talvez', 'Não']);
  mc(form, 'Sua faixa etária:', ['Até 24 anos', '25 a 34', '35 a 44', '45 ou mais', 'Prefiro não dizer']);
  var zap = form.addTextItem().setTitle('(OPCIONAL) Quer entrar no teste grátis? Deixe seu WhatsApp com DDD.')
    .setHelpText('Totalmente opcional. Se você preencher, deixa de ser anônimo(a) para mim. Usarei seu número somente para enviar o convite do teste grátis e do Desafio 21 dias, sem repassar a ninguém. Para apagar seus dados, é só pedir pelo WhatsApp que você receber, ou deixe em branco para continuar anônimo(a).')
    .setRequired(false);
  zap.setValidation(FormApp.createTextValidation().setHelpText('Digite o número com DDD')
    .requireTextMatchesPattern('^[0-9()+ -]{10,16}$').build());

  // ---------- Ramificação ----------
  q11.setChoices([
    q11.createChoice('Eu esqueço coisas, procrastino ou me sinto desorganizado(a), e quero ajuda no dia a dia', s2),
    q11.createChoice('Tenho (ou quero ter) alguém que me acompanha, como personal, mentor, nutri ou professor, e preciso ser lembrado(a) e cobrado(a) da rotina', s3),
    q11.createChoice('Sou profissional (personal, mentor, nutri, professor etc.) e acompanho alunos ou clientes', s4),
    q11.createChoice('Nenhuma, só estou curioso(a)', s2)
  ]);
  // setGoToPage num page break = destino depois da seção ANTERIOR a ele
  s3.setGoToPage(s5); // depois da Seção 2 -> Seção 5
  s4.setGoToPage(s5); // depois da Seção 3 -> Seção 5
  // depois da Seção 4 segue naturalmente para a Seção 5

  // Formulários novos podem nascer não publicados; publica se o método existir
  try { form.setPublished(true); } catch (e) {}

  // ---------- Planilha de respostas ----------
  var ss = SpreadsheetApp.create('Respostas: pesquisa de campo Téia');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  Logger.log('Link para enviar: ' + form.getPublishedUrl());
  Logger.log('Link para editar: ' + form.getEditUrl());
  Logger.log('Planilha: ' + ss.getUrl());
}

function mc(form, titulo, opcoes) {
  return form.addMultipleChoiceItem().setTitle(titulo).setChoiceValues(opcoes).setRequired(true);
}
function cb(form, titulo, opcoes) {
  return form.addCheckboxItem().setTitle(titulo).setChoiceValues(opcoes).showOtherOption(true).setRequired(true);
}
