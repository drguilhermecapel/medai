# MedAI — Roadmap Estratégico e Técnico (v2.0.1 a v4.0)

**Repositório:** `drguilhermecapel/medai`  
**Atualizado em:** 22 de dezembro de 2026  
**Baseline Atual:** Branch `main` em `0279f44` (v1.2.0 concluído) · PR #56 (`feat/roadmap-v2.0.0`, commit `af8fe17`) com CI 100% verde aguardando merge  
**Visão:** Evoluir o MedAI para o **Sistema Operacional Clínico AI-Native, Agêntico e Multimodal** de referência mundial — unindo documentação clínica zero-clique, orquestração agêntica sobre **MCP-FHIR**, fusão multimodal nativa (**CardioAI** + **RadiologyAI** + wearables) e governança de IA auditável em código aderente à [Resolução CFM nº 2.454/2026](https://sistemas.cfm.org.br/normas/arquivos/resolucoes/BR/2026/2454_2026.pdf), **SBIS NGS2 / RNDS**, **LGPD**, **HIPAA**, **FDA PCCP** e **EU AI Act**.

## Invariantes Invioláveis de Engenharia e Governança Clínica

Todas as entregas deste roadmap obedecem a seis regras bloqueantes no pipeline de CI/CD e no runtime:

1. **Autonomia Médica Absoluta (CFM nº 2.454/2026, Art. 18):** Nenhuma saída de IA pode executar prescrição, diagnóstico definitivo, assinatura ou faturamento autônomo. Todo artefato clínico gerado por IA nasce com `requires_physician_review=True`, exige aprovação explícita e permite rejeição/edição sem fricção nem penalidade.
2. **Proveniência e Separação IA vs. Médico:** Todo registro no prontuário preserva separadamente o rascunho gerado pela IA (`ai_generated_payload`), as edições do profissional (`physician_final_payload`) e o hash criptográfico encadeado no `AuditLog` (SHA-256).
3. **Classificação de Risco Visível (CFM nº 2.454/2026, Art. 13):** Cada funcionalidade de IA exibe ao usuário seu nível de risco regulatório (`baixo`, `medio`, `alto`) e seu **Model Card FAVES** (*Fair, Appropriate, Valid, Effective, Safe*).
4. **Zero Alucinação sem Fonte:** Resumos longitudinais e respostas de RAG clínico só apresentam fatos vinculados a citações verificáveis de recursos FHIR do próprio paciente. Ausência de dado é declarada explicitamente.
5. **Política de Zero Métricas Fabricadas:** Nenhuma acurácia, redução de tempo ou métrica clínica é publicada sem evidência medida em ambiente controlado, reprodutível e auditável.
6. **Segregação Regulatória SaMD:** Módulos de documentação, busca e operação administrativa são arquiteturalmente isolados de plugins de apoio diagnóstico (CardioAI, RadiologyAI), que operam sob trava `research_only=True` até a conclusão dos respectivos portões clínicos e regulatórios (ANVISA RDC nº 657/2022, FDA, CE MDR).

## Estado Atual Verificado (Baseline v1.2.0 → v2.0.0)

| Componente | Estado | Referência no Repositório |
| :--- | :--- | :--- |
| Núcleo PEP (FastAPI + Frontend) | Concluído (v1.2.0) | `main` (`0279f44`), `app/`, `frontend/` |
| Audit Ledger SHA-256 (Hash-Chained) | Pronto em PR #56 (CI verde) | `app/models.py`, `app/services/audit_service.py`, `/api/v1/audit/*` |
| Interoperabilidade FHIR R4 (Base) | Pronto em PR #56 (CI verde) | `app/services/fhir_service.py`, `/api/v1/fhir/*` |
| IA Avançada Explicável por Exame | Pronto em PR #56 (CI verde) | `app/services/advanced_ai_service.py`, `/api/v1/diagnostics/analyze-advanced/{exam_id}` |
| Testes de Integração v2.0.0 | Pronto em PR #56 (CI verde) | `tests/integration/test_roadmap_v200.py` |
| App Mobile Nativo | Pendente (movido para v3.0) | Escopo reestruturado para captura ambiente offline-first |
| PRs Legadas (#37–#53) | Pendente de limpeza manual | Encerrar em lote no GitHub antes de abrir v2.5 |

## Fase 1 — v2.0.1: Consolidação, Higiene de Repositório & Fundação Regulatória (Jan 2027)

**Objetivo:** Estabilizar a fundação v2.0.0 em `main`, eliminar dívida de segurança/repositório e codificar os pré-requisitos estruturais da Resolução CFM nº 2.454/2026 e da infraestrutura HIPAA/LGPD.

- [ ] **Higiene de Git & CI/CD**
  - [ ] Mergear PR #56 (`feat/roadmap-v2.0.0`) na `main` com todos os checks verdes (`backend-tests`, `frontend-tests`, `security-scan`, `Trivy`).
  - [ ] Encerrar as 15 PRs legadas (#37–#53) e habilitar proteção de branch em `main` (revisão obrigatória + CI verde + varredura de segredos).
  - [ ] Adicionar `ruff`, `mypy --strict`, validação de cobertura mínima e gate de integridade de auditoria (`check_audit_invariants.py`) no CI.
- [ ] **Endurecimento de Segurança (LGPD + HIPAA Security Rule)**
  - [ ] Autenticação multifator (MFA) obrigatória para todos os perfis clínicos e administrativos.
  - [ ] Criptografia AES-256 em repouso, TLS 1.3 em trânsito e gestão de chaves via KMS dedicado com rotação periódica.
  - [ ] Controle de acesso RBAC/ABAC granular (médico assistente, equipe multidisciplinar, auditor, paciente) com registro de leitura de prontuário no `AuditLog`.
- [ ] **Camada de Governança CFM nº 2.454/2026**
  - [ ] Estender `AuditLog` e schemas de IA para gravar `ai_risk_tier`, `model_version`, `prompt_version`, `ai_generated_hash` e `physician_final_hash`.
  - [ ] Implementar registro nativo de **Model Cards FAVES** (31 atributos de transparência para intervenções preditivas e 13 para baseadas em evidência) acessível via `/api/v1/governance/model-cards`.
  - [ ] Especificar o módulo de assinatura digital qualificada **ICP-Brasil (A1/A3/nuvem)** para atendimento ao nível **SBIS NGS2** e **Lei nº 13.787/2018** (guarda mínima de 20 anos).

**Critério de Saída (Gate G0-MedAI):** `main` limpa e protegida, CI 100% verde, zero vulnerabilidades críticas/altas no Trivy, MFA ativo e 100% das chamadas de IA versionadas no ledger SHA-256 com distinção IA vs. médico.

## Fase 2 — v2.5: Prontuário Zero-Clique — Ambient Scribe & RAG Longitudinal (Q1–Q2 2027)

**Objetivo:** Eliminar a digitação manual durante a consulta com captura ambiente estruturada em FHIR e fornecer memória clínica longitudinal com zero alucinação.

- [ ] **Ambient Scribe Clínico Multilíngue (PT-BR / EN / FR)**
  - [ ] Pipeline de captura de áudio (consultório presencial e telemedicina) com fluxo explícito de consentimento do paciente registrado no `AuditLog`.
  - [ ] Diarização falante-a-falante (médico vs. paciente/acompanhante) com transcrição clínica especializada e controle de retenção/descarte de áudio conforme LGPD.
  - [ ] Extração estruturada em tempo real para nota **SOAP** (Subjetivo, Objetivo, Avaliação, Plano) mapeada diretamente em recursos FHIR R4 (`Encounter`, `DocumentReference`, `Condition`, `Observation`).
  - [ ] Editor lateral com *diff* visual destacando trechos gerados pela IA vs. edições manuais do médico antes da assinatura.
- [ ] **RAG Longitudinal Verificável sobre FHIR**
  - [ ] Expandir o barramento FHIR R4 (`MedicationRequest`, `AllergyIntolerance`, `Procedure`, `Immunization`, `Observation`, `CarePlan`).
  - [ ] Indexação híbrida (busca vetorial + grafo temporal clínico) por paciente com isolamento estrito multi-tenant.
  - [ ] **Briefing Pré-Consulta ("5-Minute Chart Review"):** síntese executiva em menos de 10 segundos destacando diagnósticos ativos, medicações, alergias, exames alterados recentes e pendências de rastreamento.
  - [ ] Citações clicáveis obrigatórias vinculando cada afirmação ao ID do recurso FHIR, data e profissional emissor.
  - [ ] Motor de detecção de tendências longitudinais silenciosas (ex.: queda progressiva de TFG, elevação sustentada de HbA1c, descompensação de IC, polifarmácia).
- [ ] **Compliance & Quality Score Pré-Assinatura (0–100)**
  - [ ] Verificação em tempo real da completude clínica, justificativa diagnóstica, alergias, doses e requisitos de auditoria antes do médico assinar o prontuário.

**Critério de Saída (Gate G1-Ambient):** Piloto controlado em consultas reais (simuladas e assistenciais supervisionadas) atingindo meta de redução $\ge 40\%$ no tempo de documentação em prontuário e precisão de citação factual $\ge 98\%$ no RAG longitudinal.

## Fase 3 — v3.0: Motor Agêntico MCP-FHIR, RNDS & App Mobile Nativo (Q3 2027)

**Objetivo:** Transformar o MedAI de "prontuário que documenta" em "prontuário que executa fluxos clínicos e interoperáveis sob aprovação de 1 clique".

- [ ] **Servidor MCP-FHIR & Fluxos Agênticos Seguros**
  - [ ] Implementar servidor **Model Context Protocol (MCP)** nativo sobre a camada FHIR R4/R5 do MedAI com ferramentas segregadas por permissão (`read_*` vs. `stage_*`, proibindo `commit_*` autônomo).
  - [ ] **Order Staging Agêntico:** a partir da conversa ambiente ou comando do médico, o agente pré-monta prescrições (`MedicationRequest`), pedidos de exames (`ServiceRequest`), atestados e encaminhamentos em fila de aprovação de 1 clique.
  - [ ] Checagem clínica automatizada pré-aprovação: interações medicamentosas, alergias cruzadas, ajuste por função renal/hepática e duplicidade de exames recentes.
  - [ ] Suporte a **CDS Hooks** (`patient-view`, `order-select`, `order-sign`) para disparo contextual de alertas não intrusivos.
- [ ] **Interoperabilidade Nacional e Assinatura ICP-Brasil**
  - [ ] Conector nativo bidirecional **RNDS (Rede Nacional de Dados em Saúde)** via APIs FHIR R4 com autenticação mTLS e certificado ICP-Brasil (Decreto nº 12.560/2025).
  - [ ] Assinatura digital qualificada **ICP-Brasil** em evoluções, receitas (controle especial/simples) e laudos com carimbo do tempo e validação jurídica sem papel (CFM nº 1.821/2007).
- [ ] **App Mobile Nativo (iOS & Android — Fechamento do Escopo v2.0)**
  - [ ] Captura de áudio ambiente *offline-first* com criptografia local e sincronização automática segura.
  - [ ] Visualização rápida de briefings pré-consulta, revisão/assinatura biométrica de rascunhos e alertas *push* de resultados críticos com confirmação de leitura auditada.

**Critério de Saída (Gate G2-Agentic):** Homologação técnica do conector RNDS em ambiente de testes, assinatura ICP-Brasil validada, app iOS/Android em produção e meta de $\ge 80\%$ dos pedidos pré-montados aprovados sem necessidade de reescrita estrutural.

## Fase 4 — v3.5: Hub Multimodal Nativo — CardioAI + RadiologyAI + Wearables (Q4 2027 – Q1 2028)

**Objetivo:** Consolidar o diferencial estratégico incomparável do MedAI integrando sinais fisiológicos, imagens médicas e dados contínuos do paciente no mesmo motor de raciocínio clínico.

- [ ] **Barramento de Plugins Clínicos Especialistas**
  - [ ] Contrato padronizado de plugins via **SMART on FHIR**, **DICOMweb** (WADO-RS/STOW-RS/QIDO-RS) e **MCP**, com registro central de versões, licenças comerciais (*clean-room*) e status regulatório (`research_only` vs. `regulated_samd`).
- [ ] **Integração Nativa CardioAI (ECG 12 Derivações)**
  - [ ] Ingestão direta de traçados digitais (SCP-ECG / DICOM-ECG / XML) vinculada ao `DiagnosticReport` FHIR.
  - [ ] Exibição de achados, intervalos de confiança, mapas de atribuição e comparação seriada automática com ECGs prévios do paciente.
- [ ] **Integração Nativa RadiologyAI (6 Modalidades de Imagem)**
  - [ ] Pipeline assíncrono via DICOMweb para RX, TC, RM, US, Mamografia e Ecocardiografia com retorno em DICOM SR + FHIR `DiagnosticReport` e SLA alvo $< 15\text{ s}$ em inferência on-premise/cloud.
  - [ ] Trava regulatória rigorosa: resultados de modelos ainda em validação permanecem isolados em modo pesquisa ou *Shadow Mode*, nunca expostos como decisão clínica assistencial.
- [ ] **Integração de Wearables / PGHD & Fusão Multimodal**
  - [ ] Ingestão de dados gerados pelo paciente (Apple Health, Health Connect, MAPA/MRPA, glicosímetros) via SMART on FHIR (`Observation`).
  - [ ] Motor de síntese multimodal que correlaciona anamnese + ECG + imagem + laboratório + wearables com explicabilidade por fonte.

**Critério de Saída (Gate G3-Multimodal):** Execução estável em *Shadow Mode* hospitalar com latência fim-a-fim $< 15\text{ s}$, zero vazamento de PHI entre tenants e auditoria completa de proveniência multimodal.

## Fase 5 — v4.0: Ciclo de Receita Autônomo (RCM), Governança Contínua & Escala Global (Q2–Q4 2028)

**Objetivo:** Tornar o MedAI financeiramente autossustentável para clínicas e hospitais e certificado para operação comercial no Brasil, EUA e Europa.

- [ ] **Motor de Ciclo de Receita (RCM) & Operação Autônoma**
  - [ ] Auto-coding em tempo real sugerindo **CID-10/CID-11**, **TUSS/CBHPM** (Brasil) e **ICD-10-CM/CPT/HCC** (EUA) a partir da documentação clínica.
  - [ ] Pré-auditoria automática de glosas antes do fechamento da guia (padrão TISS/ANS e regras de operadoras).
  - [ ] Agente de *Prior Authorization* montando justificativas clínicas e anexos comprobatórios automaticamente.
  - [ ] Pré-atendimento digital, lista de espera inteligente para preenchimento automático de cancelamentos e portal do paciente omnichannel.
- [ ] **Observabilidade Clínica, Drift & Revisão Periódica (CFM nº 2.454/2026)**
  - [ ] Monitoramento contínuo de *data drift*, calibração e equidade demográfica (sexo, faixa etária, região) em produção.
  - [ ] Suporte a parametrização local e calibração controlada por instituição, com trilha de versionamento compatível com **FDA PCCP** (*Predetermined Change Control Plan*).
- [ ] **Certificações e Prontidão Regulatória**
  - [ ] Certificação **SBIS NGS2** (Brasil).
  - [ ] Auditoria **SOC 2 Type II** e prontidão **HITRUST** / **HIPAA Privacy & Security Rule**.
  - [ ] Pacote de documentação técnica para **ANVISA RDC nº 657/2022** e **EU AI Act (Art. 6(1))** aplicável aos módulos classificados como SaMD.

**Critério de Saída (Gate G4-Global):** Certificação SBIS NGS2 e SOC 2 Type II obtidas, redução mensurada de glosas $\ge 30\%$ em clientes piloto, SLA de disponibilidade $\ge 99{,}9\%$ e plano de vigilância pós-mercado (PMS) ativo.

## Matriz Consolidada de Exit Gates e KPIs

| Fase | Janela Alvo | Entregas Nucleares | KPI Alvo (Meta) | Gate de Aprovação |
| :--- | :--- | :--- | :--- | :--- |
| **v2.0.1** | Jan 2027 | Merge PR #56, MFA/KMS, CFM 2.454, FAVES Cards | 100% das chamadas de IA no ledger SHA-256 | `G0-MedAI`: CI 100% verde + zero CVEs críticas |
| **v2.5** | Q1–Q2 2027 | Ambient Scribe + RAG Longitudinal + Score 0–100 | Tempo de nota $-40\%$ · Citação factual $\ge 98\%$ | `G1-Ambient`: Piloto clínico auditado |
| **v3.0** | Q3 2027 | MCP-FHIR + Order Staging + RNDS + App Mobile | $\ge 80\%$ pedidos aprovados sem reescrita | `G2-Agentic`: RNDS mTLS + ICP-Brasil + Mobile live |
| **v3.5** | Q4 2027–Q1 2028 | Hub Multimodal (CardioAI + RadiologyAI + PGHD) | Latência multimodal $< 15\text{ s}$ | `G3-Multimodal`: Shadow Mode hospitalar aprovado |
| **v4.0** | Q2–Q4 2028 | RCM Autônomo + Drift Monitor + Certificações | Glosas $-30\%$ · Disponibilidade $\ge 99{,}9\%$ | `G4-Global`: SBIS NGS2 + SOC 2 Type II + Dossiê SaMD |

## Referências Regulatórias e Técnicas Base

- **Brasil:** [Resolução CFM nº 2.454/2026](https://sistemas.cfm.org.br/normas/arquivos/resolucoes/BR/2026/2454_2026.pdf) (IA na Medicina); Resolução CFM nº 1.821/2007 e Manual de Certificação SBIS (NGS2); Lei nº 13.787/2018 (Prontuário Eletrônico); LGPD (Lei nº 13.709/2018); Decreto nº 12.560/2025 (RNDS / FHIR R4); ANVISA RDC nº 657/2022 (SaMD).
- **Internacional:** [ONC HTI-1 / FAVES Framework](https://healthit.gov/regulations/hti-rules/hti-1-final-rule/) e regra final HTI-5 (dez/2026); HIPAA Privacy & Security Rules (atualizações 2026–2027); FDA Predetermined Change Control Plan (PCCP); EU AI Act (Art. 6(1)) e MDCG 2025-6; HL7 FHIR R4/R5, SMART on FHIR, CDS Hooks, DICOMweb e Model Context Protocol (MCP).
