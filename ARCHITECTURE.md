# MedAI — Arquitetura Técnica Alvo (AI-Native Clinical OS)

**Repositório:** `drguilhermecapel/medai`

**Versão da Especificação:** 3.0 (Alinhada ao `ROADMAP.md` v2.0.1 → v4.0)

**Data:** 22 de dezembro de 2026

**Stack Base Atual:** Backend Python / FastAPI (`app/`), Frontend Web (`frontend/`), FHIR R4 (`app/services/fhir_service.py`), Ledger SHA-256 (`app/services/audit_service.py`), IA Explicável (`app/services/advanced_ai_service.py`).

## 1. Visão Arquitetural Geral

O MedAI adota uma arquitetura **AI-Native, Event-Driven e Interoperável por Construção**, na qual **HL7 FHIR R4/R5** é o modelo canônico de dados clínicos, **Model Context Protocol (MCP)** é o barramento seguro entre agentes de IA e o prontuário, e um **Ledger Criptográfico SHA-256** garante rastreabilidade imutável de toda ação humana ou algorítmica.

```
flowchart TB
    subgraph Clients["Camada de Experiência Clínica"]
        Web["Web App Clínico (frontend/)"]
        Mobile["App Mobile Nativo (iOS/Android Offline-First)"]
        Portal["Portal do Paciente / Telemedicina"]
    end

    subgraph Edge["Segurança, Identidade & Borda"]
        Gateway["API Gateway (TLS 1.3 + MFA + RBAC/ABAC)"]
        Sign["Serviço de Assinatura ICP-Brasil (A1/A3/Nuvem)"]
    end

    subgraph Core["Núcleo FastAPI (app/)"]
        FHIR["FHIR R4/R5 Engine (app/services/fhir_service.py)"]
        Audit["Hash-Chained Audit Ledger SHA-256 (app/services/audit_service.py)"]
        Gov["Governance Engine (CFM 2.454/2026 + FAVES Model Cards)"]
        Stage["Order Staging & Human-in-the-Loop Gate"]
    end

    subgraph AI["Camada de Inteligência Artificial"]
        Ambient["Ambient Scribe Pipeline (ASR + Diarização + SOAP)"]
        RAG["Longitudinal Clinical RAG (Vetorial + Grafo Temporal)"]
        MCP["Servidor MCP-FHIR (Read/Stage Tools + CDS Hooks)"]
        RCM["Motor RCM & Compliance Score (0-100)"]
    end

    subgraph Multimodal["Hub Multimodal Especialista"]
        Cardio["CardioAI Plugin (ECG 12 Derivações)"]
        Radio["RadiologyAI Plugin (DICOMweb: RX/TC/RM/US/MG/Eco)"]
        PGHD["Wearables & PGHD (SMART on FHIR)"]
    end

    subgraph External["Interoperabilidade Externa"]
        RNDS["RNDS Brasil (FHIR R4 + mTLS ICP-Brasil)"]
        PACS["PACS / RIS Hospitalar (DICOMweb)"]
        Payers["Operadoras / Convênios (TISS/TUSS)"]
    end

    Clients --> Gateway
    Gateway --> Core
    Gateway --> Ambient
    Core --> Sign
    Ambient --> FHIR
    Ambient --> Stage
    RAG --> FHIR
    MCP --> FHIR
    MCP --> Stage
    RCM --> FHIR
    MCP --> Multimodal
    Core --> Audit
    Gov --> Audit
    FHIR --> RNDS
    Radio --> PACS
    RCM --> Payers

```

### Princípio de Segregação Arquitetural (Core PEP vs. Módulos SaMD)

Para proteger a velocidade de evolução do prontuário sem contaminar o escopo regulatório de dispositivos médicos:

* **Domínio Core PEP (Software de Gestão/Documentação):** Prontuário, agenda, busca longitudinal, ambient scribe, compliance score e RCM.

* **Domínio Plugins Clínicos (SaMD / Research-Only):** Modelos diagnósticos especializados (**CardioAI**, **RadiologyAI**) executados em microsserviços isolados, comunicando-se exclusivamente via contratos versionados (**MCP / SMART on FHIR / DICOMweb**) e protegidos por flags de runtime (`regulatory_mode: "research_only" | "shadow_mode" | "regulated_samd"`).

## 2. Servidor MCP-FHIR e Motor Agêntico Clínico

### 2.1 Arquitetura do Servidor MCP-FHIR (`app/mcp/`)

Em vez de conceder acesso direto ao banco de dados a modelos de linguagem, toda leitura e ação de agentes passa pelo servidor **MCP-FHIR**, que impõe autenticação por escopo clínico, mascaramento mínimo de PHI e auditoria automática.

| Categoria MCP | Ferramentas Expostas | Permissão | Efeito no Prontuário | 
| ----- | ----- | ----- | ----- | 
| **Leitura Clínica** | `fhir.get_patient_bundle`, `fhir.search_observations`, `fhir.get_medications`, `fhir.get_diagnostic_reports` | `scope:clinical.read` | Somente leitura + registro de acesso no `AuditLog` | 
| **Raciocínio & Síntese** | `rag.get_longitudinal_brief`, `cds.check_drug_interactions`, `rcm.score_note_compliance` | `scope:ai.assist` | Retorna JSON estruturado com citações obrigatórias | 
| **Preparação (Staging)** | `stage.create_soap_draft`, `stage.propose_medication_order`, `stage.propose_exam_request`, `stage.propose_coding` | `scope:clinical.stage` | Cria rascunho em tabela `StagedAction` (`requires_physician_review=True`) | 
| **Ação Definitiva** | *Não exposta a agentes MCP* | Exclusivo humano autenticado | Exige ação explícita na UI + assinatura ICP-Brasil / sessão MFA | 

### 2.2 Máquina de Estados de *Order Staging* (Human-in-the-Loop)

Nenhuma entidade clínica criada por IA se torna ativa no prontuário sem percorrer a máquina de estados determinística abaixo:

```
stateDiagram-v2
    [*] --> DraftAI: "Agente gera proposta (MCP stage.*)"
    DraftAI --> SafetyChecked: "CDS Hooks (Alergias / Interações / Dose)"
    SafetyChecked --> PendingReview: "Exibido na UI com diff + risk_tier"
    PendingReview --> EditedByPhysician: "Médico edita campos"
    PendingReview --> Rejected: "Médico rejeita (sem penalidade)"
    EditedByPhysician --> SignedAndCommitted: "Assinatura ICP-Brasil / MFA"
    PendingReview --> SignedAndCommitted: "Aprovação 1-clique + Assinatura"
    SignedAndCommitted --> Dispatched: "FHIR Commit + AuditLog SHA-256 + RNDS"
    Rejected --> [*]: "Logado no AuditLog para telemetria"

```

## 3. Pipeline de Ambient Scribe e Longitudinal Clinical RAG

### 3.1 Fluxo de Escuta Ambiente (Zero-Clique)

1. **Consentimento Auditável:** Antes de abrir o microfone (web ou app mobile), a interface registra o consentimento do paciente vinculado ao `encounter_id` e gravado no `AuditLog`.

2. **Captura & Streaming Criptografado:** Áudio transmitido em chunks (WebRTC/WebSocket sobre TLS 1.3) com suporte a buffer local criptografado no app mobile (*offline-first*).

3. **ASR Clínico + Diarização:** Transcrição multilíngue (PT-BR, EN, FR) com separação de falantes (`clinician`, `patient`, `companion`) e vocabulário médico normalizado (SNOMED-CT / CID-10 / DCB).

4. **Extração Estruturada FHIR:** Geração simultânea de:

   * Nota **SOAP** em `DocumentReference` (`status="preliminary"`).

   * Entidades estruturadas candidatas (`Condition`, `Observation`, `MedicationRequest`, `ServiceRequest`) enviadas para a fila de *Order Staging*.

   * **Compliance Score (0–100):** Verificação determinística + LLM contra checklist clínico e regras de faturamento antes da assinatura.

5. **Política de Retenção de Áudio:** Por padrão (LGPD — minimização de dados), o áudio bruto é descartado automaticamente após validação da transcrição e assinatura da nota, mantendo-se o texto auditado e os hashes criptográficos.

### 3.2 Longitudinal Clinical RAG (Zero Alucinação)

O serviço `app/services/clinical_rag_service.py` opera em arquitetura híbrida sobre o prontuário FHIR do paciente:

* **Camada Vetorial (Semântica):** Embeddings de notas clínicas, evoluções e laudos narrativos segmentados por seção SOAP, estritamente particionados por `tenant_id` e `patient_id`.

* **Camada Temporal Estruturada (SQL/FHIR):** Consultas exatas sobre séries temporais de `Observation` (creatinina, TFG, HbA1c, troponina, PA, peso), `MedicationRequest` e `Condition`, evitando erros numéricos de busca puramente vetorial.

* **Contrato de Saída com Proveniência Obrigatória:** Todo item retornado pelo RAG segue o schema:

```
{
  "claim": "Queda progressiva da TFG estimada de 68 para 49 mL/min/1,73m2 nos últimos 9 meses.",
  "clinical_significance": "high",
  "citations": [
    {
      "resource_type": "Observation",
      "resource_id": "obs-2026-03-14-egfr",
      "effective_date": "2026-03-14",
      "excerpt": "TFG (CKD-EPI): 68 mL/min/1,73m2"
    },
    {
      "resource_type": "Observation",
      "resource_id": "obs-2026-12-10-egfr",
      "effective_date": "2026-12-10",
      "excerpt": "TFG (CKD-EPI): 49 mL/min/1,73m2"
    }
  ],
  "requires_physician_review": true,
  "ai_risk_tier": "medio"
}

```

## 4. Hub Multimodal Nativo (CardioAI + RadiologyAI + PGHD)

O Hub Multimodal (`app/services/multimodal_hub_service.py`) transforma o MedAI em uma plataforma de raciocínio sobre **texto + voz + sinal fisiológico + imagem médica + dispositivos vestíveis**.

| Plugin Especialista | Protocolo de Ingestão | Saída Padronizada | Modo de Execução e Trava Regulatória | 
| ----- | ----- | ----- | ----- | 
| **CardioAI** | SCP-ECG / DICOM-ECG / XML 12 derivações | FHIR `DiagnosticReport` + achados + IC 95% + atribuição por derivação | Assíncrono (`< 5s`) · Flag `regulatory_mode` explícita | 
| **RadiologyAI** | DICOMweb (`STOW-RS` / `WADO-RS` / `QIDO-RS`) | DICOM SR + FHIR `DiagnosticReport` + heatmaps/coordenadas | Assíncrono (`< 15s` alvo) · Respeita `research_only=True` / `MEDAI_SHADOW_MODE` | 
| **Wearables / PGHD** | SMART on FHIR (Apple Health / Health Connect) | Séries temporais FHIR `Observation` (FC, PA, SpO2, glicemia, peso) | Sincronização contínua com consentimento do paciente | 

### Motor de Fusão Clínica Cross-Modal

Quando múltiplos exames e sinais estão presentes no mesmo episódio (`Encounter`), o orquestrador multimodal:

1. Coleta os `DiagnosticReport` estruturados do CardioAI e RadiologyAI (apenas quando autorizados para o modo operacional vigente).

2. Cruza os achados com os dados laboratoriais (`Observation`) e história clínica (RAG).

3. Gera uma hipótese diferencial estratificada por risco com atribuição explícita por modalidade (ex.: peso do achado no ECG vs. biomarcador vs. imagem) e `requires_physician_review=True`.

## 5. Governança de IA em Código, Segurança e Conformidade

### 5.1 Conformidade Nativa com a Resolução CFM nº 2.454/2026

O módulo `app/services/governance_service.py` traduz os dispositivos da [Resolução CFM nº 2.454/2026](https://sistemas.cfm.org.br/normas/arquivos/resolucoes/BR/2026/2454_2026.pdf) diretamente em restrições de banco de dados e API:

* **Classificação de Risco (Art. 13):** Todo endpoint de IA retorna obrigatoriamente `ai_risk_tier` (`baixo`, `medio`, `alto`) e bloqueia funcionalidades classificadas como risco `inaceitavel`.

* **Autonomia Médica (Art. 18, § 1º):** A API registra `physician_decision` (`accepted`, `edited`, `rejected`) sem gerar alertas punitivos ou bloqueios de fluxo quando o médico rejeita a recomendação.

* **Auditabilidade e Parametrização Local:** Interfaces administrativas para a Comissão de IA e Telemedicina da instituição (Art. 15) ajustarem limiares de alerta, visualizarem taxas de aceite/rejeição, auditarem *drift* e exportarem relatórios de revisão periódica.

* **Model Cards FAVES:** Cada modelo registrado no MedAI mantém um registro JSON estruturado cobrindo uso pretendido, população de validação, limitações fora de escopo, métricas de equidade, versão e data da última auditoria.

### 5.2 Extensão do Hash-Chained Audit Ledger (SHA-256)

Expandindo `app/services/audit_service.py` (já entregue na PR #56), todo evento crítico grava:

```
{
  "event_id": "evt_01J...",
  "previous_hash": "sha256_do_registro_anterior",
  "event_hash": "sha256(canonical_payload + previous_hash)",
  "timestamp_utc": "2026-12-22T22:55:00Z",
  "tenant_id": "clinic_sp_001",
  "actor_id": "crm_sp_123456",
  "actor_role": "physician",
  "action": "SIGN_ENCOUNTER_NOTE",
  "fhir_resource_ref": "DocumentReference/doc-9841",
  "ai_metadata": {
    "used_ai": true,
    "model_id": "medai-soap-v2.5",
    "ai_risk_tier": "baixo",
    "ai_generated_hash": "sha256_rascunho_ia",
    "physician_final_hash": "sha256_texto_assinado",
    "edit_distance_ratio": 0.14,
    "physician_decision": "edited"
  },
  "signature_metadata": {
    "standard": "ICP-Brasil-AD-RB",
    "certificate_serial": "REDACTED_SERIAL",
    "tsa_timestamp": "2026-12-22T22:55:01Z"
  }
}

```

### 5.3 Segurança, Privacidade e Interoperabilidade Brasil/Global

* **Criptografia & Identidade:** AES-256-GCM em repouso (envelope encryption via KMS com rotação), TLS 1.3 em trânsito, MFA obrigatório (WebAuthn/TOTP), sessões de curta duração e segregação estrita por `tenant_id` com Row-Level Security (RLS) no PostgreSQL.

* **SBIS NGS2 & Lei nº 13.787/2018:** Assinatura digital qualificada ICP-Brasil (PAdES/CAdES/XAdES), integridade verificável via `/api/v1/audit/verify`, backup imutável (WORM) com política de retenção mínima de 20 anos (Brasil) e mínimo de 6 anos para logs de auditoria HIPAA (EUA).

* **Integração RNDS:** Serviço dedicado `app/services/rnds_service.py` gerenciando troca de token mTLS com certificado ICP-Brasil da instituição e envio/consulta de documentos clínicos em FHIR R4 (Sumário de Alta, Registro de Atendimento Clínico, Resultados de Exames).

* **Shadow Mode & Drift Monitor:** Replicando a disciplina de engenharia do RadiologyAI, qualquer novo modelo ou atualização de peso roda primeiro em `MEDAI_SHADOW_MODE=true` (saída oculta da interface clínica, gravada apenas em telemetria) antes de liberação controlada.

## 6. Estrutura de Diretórios Alvo (`app/`) e Contratos de API

```
app/
├── main.py
├── core/
│   ├── security.py              # MFA, JWT/OIDC, RBAC/ABAC, KMS
│   └── config.py                # Flags regulatórias (research_only, shadow_mode)
├── models/
│   ├── clinical.py              # Patient, Encounter, Exam, StagedAction
│   ├── audit.py                 # AuditLog (SHA-256 hash chain + AI metadata)
│   └── governance.py            # ModelCardFAVES, DriftMetric, ConsentRecord
├── routers/
│   ├── fhir.py                  # /api/v1/fhir/* (R4/R5 completo)
│   ├── audit.py                 # /api/v1/audit/chain, /record, /verify
│   ├── diagnostics.py           # /api/v1/diagnostics/analyze-advanced/{exam_id}
│   ├── ambient.py               # /api/v1/ambient/sessions, /stream, /finalize
│   ├── rag.py                   # /api/v1/rag/patient/{id}/brief, /query
│   ├── staging.py               # /api/v1/staging/actions/{id}/approve|reject
│   ├── multimodal.py            # /api/v1/multimodal/cardioai, /radiologyai
│   ├── governance.py            # /api/v1/governance/model-cards, /drift
│   └── rcm.py                   # /api/v1/rcm/compliance-score, /auto-code
├── mcp/
│   ├── server.py                # Servidor MCP-FHIR (read_* e stage_* tools)
│   └── cds_hooks.py             # Endpoints CDS Hooks (patient-view, order-sign)
└── services/
    ├── fhir_service.py
    ├── audit_service.py
    ├── advanced_ai_service.py
    ├── ambient_scribe_service.py
    ├── clinical_rag_service.py
    ├── multimodal_hub_service.py
    ├── governance_service.py
    ├── icp_signature_service.py
    ├── rnds_service.py
    └── rcm_service.py

```

### Contratos de Endpoints Prioritários (v2.5 → v3.5)

| Endpoint | Método | Função | Gate de Segurança | 
| ----- | ----- | ----- | ----- | 
| `/api/v1/ambient/sessions` | `POST` | Inicia sessão ambiente com consentimento auditado | MFA + Consentimento obrigatório | 
| `/api/v1/rag/patient/{id}/brief` | `GET` | Gera briefing pré-consulta com citações FHIR | RBAC + Zero afirmação sem fonte | 
| `/api/v1/staging/actions/{id}/approve` | `POST` | Converte rascunho de IA em recurso FHIR assinado | Exclusivo médico + ICP-Brasil | 
| `/api/v1/multimodal/fuse/{encounter_id}` | `POST` | Fusão clínica (texto + CardioAI + RadiologyAI + PGHD) | Respeita `regulatory_mode` por plugin | 
| `/api/v1/governance/model-cards` | `GET` | Expõe Model Cards FAVES e risco CFM 2.454/2026 | Público interno/institucional | 
| `/api/v1/audit/verify` | `GET` | Verifica integridade matemática da cadeia SHA-256 | Auditor / Diretoria Técnica | 
