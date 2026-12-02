-- Camada de dados pronta para IA (PostgreSQL). Gerada a partir dos layouts legados.
-- Dados pessoais sensíveis (documento, data de nascimento, telefones) ficam FORA desta camada.
CREATE TABLE conta (
  conta_id            BIGINT PRIMARY KEY,           -- ACCT-ID
  ativa               BOOLEAN NOT NULL,             -- ACCT-ACTIVE-STATUS ('Y'/'N')
  saldo_atual         NUMERIC(12,2) NOT NULL,       -- ACCT-CURR-BAL
  limite_credito      NUMERIC(12,2) NOT NULL,       -- ACCT-CREDIT-LIMIT
  limite_saque        NUMERIC(12,2) NOT NULL,       -- ACCT-CASH-CREDIT-LIMIT
  data_abertura       DATE,                         -- ACCT-OPEN-DATE
  data_expiracao      DATE,                         -- ACCT-EXPIRAION-DATE (grafia original com erro)
  credito_ciclo       NUMERIC(12,2) NOT NULL,       -- ACCT-CURR-CYC-CREDIT
  debito_ciclo        NUMERIC(12,2) NOT NULL,       -- ACCT-CURR-CYC-DEBIT (armazenado negativo)
  grupo_juros         TEXT                          -- ACCT-GROUP-ID
);
COMMENT ON COLUMN conta.debito_ciclo IS 'Débitos do ciclo; o legado guarda valores negativos aqui';
CREATE TABLE cartao (
  numero_cartao       CHAR(16) PRIMARY KEY,         -- XREF-CARD-NUM
  cliente_id          BIGINT NOT NULL,              -- XREF-CUST-ID
  conta_id            BIGINT NOT NULL               -- XREF-ACCT-ID (sem FK: o legado aceita cartão de conta inexistente -> rejeição 101)
);
CREATE TABLE tipo_transacao (tipo_cd CHAR(2) PRIMARY KEY, descricao TEXT NOT NULL);
CREATE TABLE categoria_transacao (tipo_cd CHAR(2), categoria_cd INT, descricao TEXT NOT NULL, PRIMARY KEY (tipo_cd, categoria_cd));
CREATE TABLE saldo_categoria (
  conta_id BIGINT, tipo_cd CHAR(2), categoria_cd INT,
  saldo NUMERIC(11,2) NOT NULL,                     -- TRAN-CAT-BAL
  PRIMARY KEY (conta_id, tipo_cd, categoria_cd)
);
CREATE TABLE transacao (
  transacao_id        CHAR(16) PRIMARY KEY,         -- TRAN-ID
  tipo_cd CHAR(2), categoria_cd INT, origem TEXT, descricao TEXT,
  valor               NUMERIC(11,2) NOT NULL,       -- TRAN-AMT (negativo = pagamento/estorno)
  estabelecimento_id  BIGINT, estabelecimento TEXT, cidade TEXT, cep TEXT,
  numero_cartao       CHAR(16),
  conta_id            BIGINT,                       -- derivado via cartão (não existe no registro legado)
  criada_em           TEXT,                         -- TRAN-ORIG-TS
  processada_em       TEXT                          -- TRAN-PROC-TS
);
CREATE TABLE rejeicao (
  transacao_id CHAR(16), valor NUMERIC(11,2), numero_cartao CHAR(16), criada_em TEXT,
  motivo_cd INT NOT NULL,                           -- WS-VALIDATION-FAIL-REASON
  motivo TEXT NOT NULL,                             -- descrição original (inglês)
  explicacao TEXT NOT NULL                          -- explicação de negócio em português (camada IA)
);
