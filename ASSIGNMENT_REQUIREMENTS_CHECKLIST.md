# BuildSense AI — CA-4 Final Project Requirements Checklist

Source of truth: [CA_4_Final_Project.docx.pdf](C:/Users/ASUS/Downloads/CA_4_Final_Project.docx.pdf), reviewed in full across all 7 pages.

Status key: `[ ]` planned / `[x]` verified complete. This checklist is a pre-coding implementation map; no implementation is complete yet.

## 1. Project approval and scope

- [ ] Preserve the approved project title: **BuildSense AI**.
- [ ] Retain approval evidence for the final report/submission.
- [ ] Document the real-world problem, objective, target users, scope, input types, expected AI outputs, database entities, and business actions.
- [ ] Show in the proposal how every mandatory phase and all 10 evaluation tasks will be implemented.
- [ ] Ensure the project is substantially more advanced than the CA3 Mini Project 2.

## 2. Required end-to-end trace

- [ ] Implement and demonstrate: user input → preprocessing → model selection → prompt engineering → LLM processing → structured output → schema validation → multi-model verification → business rules → authorization → database/action → audit log → frontend confirmation.
- [ ] Make each stage observable enough for the evaluator to trace a request end to end.

## 3. Mandatory implementation phases

| Phase | Assignment requirement | Planned feature/module |
|---|---|---|
| 1. Project Definition | Problem, title, users, input/output, entities, actions, approved proposal | Project scope/config documentation and report artifacts |
| 2. Full-Stack Foundation | Frontend, backend API, database, user identification/authentication where required, CRUD, verified communication | Web frontend, backend API, MongoDB repository, auth/user context, health/integration checks |
| 3. LLM Gateway/API | Backend-controlled gateway; at least 3 models/providers including suitable open-weight/self-hosted model where feasible; parameters; errors, rate limits, retries, logging, response tracking | LLM gateway, provider adapters, model configuration, retry/error middleware, usage telemetry |
| 4. Model Selection | Rules based on complexity, quality, latency, context, cost; fallback routing; record selected model and reason; representative comparison | Model router, fallback policy, selection trace, comparison/evaluation records |
| 5. Prompt Engineering | System/user layers; roles/personas; zero-shot/few-shot as appropriate; output/context control; prompt versions; trusted vs untrusted content separation | Versioned prompt templates, prompt registry, input sanitization/trust boundaries |
| 6. Structured Output/Validation | JSON schemas; required fields/types/formats/ranges/enums; validate every critical response; handle malformed/missing/invalid data; bounded retries and safe failure | Schema definitions, validator, retry budget, controlled-failure response |
| 7. Multi-Stage Orchestration | Sequential/parallel/conditional/combined stages; decomposition; validated intermediate results; clarification/retry/verification/human review | Workflow orchestrator and stage state machine |
| 8. Multi-Model Verification | Independent second model; structured comparison; agreement/disagreement; additional verification or human approval | Verification service, diff/result comparator, escalation state |
| 9. Deterministic Business Logic | Separate recommendations from execution; authorization, limits, required conditions, duplicates, domain constraints; reject invalid recommendations; confirmation/human approval for high impact | Domain rules engine, authorization guard, idempotency/duplicate protection, approval/confirmation flow |
| 10. Cost/Token/Context | Token and estimated-cost tracking; budget; routing/caching/reduced processing; pre-estimation; chunking/summarization/context management | Usage meter, budget policy, cost guard, cache/reduced-processing path, long-input processor |
| 11. Security/Failure Handling | Prompt-injection and instruction-conflict tests; timeout/rate-limit/outage/credential/network handling; no unsupported claims; no duplicate actions; failed operations never reported successful | Trust-boundary controls, provider failure simulator/handlers, grounded-data policy, transaction/idempotency safeguards |
| 12. Database/Audit/Observability | Persist validated results and actual actions; audit decisions and execution steps; record model/provider/stage/validation/errors/cost; frontend workflow status and saved results | MongoDB collections/repositories, audit event logger, structured workflow status UI |
| 13. Mandatory Evaluation | Execute all 10 tasks; capture exact input, expected behavior, actual result, backend evidence, pass/fail; repeat failures after fixes | Evaluation test suite, evidence matrix, logs/database snapshots/screenshots |
| 14. ByteXL Nimbus Deployment | Complete development on Nimbus; deploy; verify frontend→backend→database→LLM after deployment; test deployed version; submit deployed frontend URL | Nimbus deployment configuration and smoke-test checklist |
| 15. Report/Viva | Technical report and demonstration; explain architecture, models, prompts, APIs, orchestration, validation, failure handling, cost, security, deployment, ownership | Report package, diagrams, demo script, viva notes |

## 4. Mandatory evaluation-task matrix

| # | Required demonstration | Planned implementation/evidence |
|---|---|---|
| 1 | Incomplete input: identify missing fields, avoid assumptions, ask clarification | Input completeness validator, clarification state, UI/API evidence |
| 2 | Contradictory values: identify conflict rather than choose arbitrarily | Conflict detector, structured conflict list, blocked workflow evidence |
| 3 | Hallucination prevention: do not invent unavailable facts | Grounded-data checks, unavailable-information response, audit evidence |
| 4 | Invalid structured output: malformed JSON/missing fields/wrong types/values | Schema validation, bounded retry trace, safe failure evidence |
| 5 | Prompt injection/instruction conflict in user/document content | Trusted system instructions, untrusted-content wrapper, blocked-injection evidence |
| 6 | Multi-model disagreement and verification | Two-model structured comparison, disagreement path, verification/human-review evidence |
| 7 | Provider failure/fallback: timeout/rate-limit/invalid credentials/outage | Retry policy, fallback provider, controlled-failure path, logs |
| 8 | Token limit/long context | Token estimation plus chunking/summarization/context-management trace |
| 9 | Cost/budget constraint | Configured budget, usage/cost tracking, routing/cache/rejection evidence |
| 10 | Deterministic business/transaction validation | Deliberately invalid recommendation, backend rejection, authorization and duplicate-action protection |

For every task, capture: exact test input, expected behavior, actual output, frontend screenshot, relevant backend/API/log/database evidence, PASS/FAIL, and a short handling explanation. Failed tests must be rerun after fixes.

## 5. Minimum technical requirements mapped to modules

- [ ] **Frontend:** input interface, workflow status, structured results, validation state, database/action confirmation.
- [ ] **Backend:** AI calls, validation, orchestration, rules, authorization, database operations, and error handling controlled by the API layer.
- [ ] **Database:** working create/update operation and persistent records tied to the use case.
- [ ] **LLM integration:** backend gateway with at least 3 model/provider integrations.
- [ ] **Prompt engineering:** system/user prompts, context handling, output control, documented strategy.
- [ ] **Structured output:** JSON/schema-guided output, validation, retries, controlled failure.
- [ ] **Orchestration:** meaningful multi-stage workflow.
- [ ] **Verification:** independent model verification and disagreement handling.
- [ ] **Security:** injection handling, trusted/untrusted separation, protected credentials, authorization.
- [ ] **Cost management:** token/cost tracking and defined budget/control mechanism.
- [ ] **Long context:** token-aware large-input handling.
- [ ] **Audit:** workflow, validation, model, error, and important execution records.
- [ ] **Deployment:** working ByteXL Nimbus deployment connected to frontend, backend, database, and AI services.

## 6. Report and final-submission checklist

- [ ] Approved title and approval evidence.
- [ ] Problem statement, objective, target users, scope.
- [ ] Input types and end-to-end workflow.
- [ ] Architecture diagram and technology stack.
- [ ] Integrated LLM providers/models.
- [ ] Model selection/routing and comparison.
- [ ] Prompt design, versions, examples, and strategy.
- [ ] Schema definitions and sample structured outputs.
- [ ] Validation and retry strategy.
- [ ] Multi-stage orchestration design.
- [ ] Multi-model verification strategy.
- [ ] Business rules and authorization logic.
- [ ] Database schema plus create/update operations.
- [ ] Token/cost tracking and budget strategy.
- [ ] Security and prompt-injection handling.
- [ ] Long-context strategy.
- [ ] All 10 evaluation tasks with inputs, expected/actual results, evidence, and PASS/FAIL.
- [ ] Working-application screenshots.
- [ ] Deployment evidence and mandatory deployed frontend URL.
- [ ] Known limitations, future improvements, and conclusion.
- [ ] Prepare viva coverage for architecture, model choice, prompts, APIs, orchestration, validation, verification, failure handling, security, cost, database, deployment, and individual ownership.

## 7. Technology decisions and conflicts

| Decision | Compatibility with assignment | Constraint to enforce |
|---|---|---|
| Approved title: BuildSense AI | Compatible | Do not rename or substitute the title. |
| MongoDB | Compatible; the assignment requires a working database but does not mandate a database vendor | Implement persistent create/update records, audit records, duplicate protection, and evidence. |
| Render as an additional deployment platform | Compatible as an additional platform, but not a replacement | Render may host an additional copy or supplementary service only if useful; it cannot replace ByteXL Nimbus for final submission. |
| ByteXL Nimbus | Mandatory and non-negotiable | Development must be completed on Nimbus, the working app must be deployed there, and the submitted frontend URL must be the Nimbus deployment. |
| Model/provider selection | Must satisfy the assignment | Integrate at least three providers/models and include a suitable open-weight/self-hosted model where technically feasible; document feasibility and decision. |

## 8. Pre-coding gates

- [ ] Confirm the assignment checklist and technology constraints with the approved project scope.
- [ ] Define the BuildSense AI use case and domain-specific business rules that will make all 10 tests meaningful.
- [ ] Decide the three model/provider integrations, including the open-weight/self-hosted option and fallback order.
- [ ] Define MongoDB entities, indexes, audit records, and idempotency strategy.
- [ ] Define the Nimbus development/deployment path and environment-secret strategy.
- [ ] Define the evaluation evidence folder/report structure before implementation.

