# Retrieving Selected Options and Choices from a Windchill Variant Specification

> **Public technical example for the PTC Support MCP for Claude Code**

## Example engineering question

> **How can I retrieve the selected Options and Choices from a Variant Specification in Windchill?**

## Prompt used in Claude Code

> How can I retrieve the selected Options and Choices from a Variant Specification in Windchill? Search the PTC Knowledge Base for the relevant technical guidance and create a detailed database relationship diagram showing the correct tables, link tables, join columns, master/version relationships, and the complete path from Variant Specification to selected Choices and Options. Clearly distinguish PTC-documented relationships from any inferred relationships.

## Why this example matters

This is where the MCP approach adds value beyond conventional Knowledge Base browsing.

Instead of manually searching, opening multiple CS articles, interpreting SQL joins, and reconstructing Windchill master/version/link relationships, **Claude Code + PTC Support MCP** can start directly from the engineering question and build an evidence-grounded technical view.

The analysis can then move beyond article retrieval:

**PTC knowledge → database relationships → Windchill object model → supported design/API approach → performance → supportability → upgradeability → Solution Architect recommendation**

The objective is not simply to find PTC knowledge. It is to make that knowledge actionable within the Windchill engineering workflow.

> **Search finds knowledge. MCP helps apply it.**

---

## Executive technical assessment

The retrieved PTC Technical Support evidence describes a database path from a `WTPart` iteration to a `VariantSpec`, through its `NavigationCriteria` and `ATONavigationFilter`, to selected `ATOChoiceMaster` records, and from each selected choice to the associated option and option master.

The database relationships are useful for **read-only diagnostics and reporting**, but they depend on internal Windchill schema details and may vary by release or configuration mode. For application integration or upgrade-resilient retrieval, prefer the documented **WRS / NavigationCriteria** approach when it satisfies the requirement.

## Recommended supported route

The strongest supportability-oriented route identified in the research is:

1. Retrieve the Variant Specification through an appropriate supported interface.
2. Obtain its `NavigationCriteria` representation.
3. Read the option filter and its selected `ChoiceValues`.
4. Resolve choice and option details through supported Windchill/WRS resources where available.

The database model below should be treated as a diagnostic and architectural aid, not as permission to modify Windchill data directly.

> **Never update Windchill business data directly in the database.**

---

## Evidence sources and applicability

| Article | Applies To | Contribution to this analysis | Applicability assessment |
|---|---|---|---|
| **CS473935** | Windchill PDMLink 12.1 to 13.1 | Principal database join path from `WTPart` and `VariantSpec` to selected choices and options | Directly applicable within the stated range; confirm the target release |
| **CS328614** | Windchill PDMLink 11.0 | Similar selection path plus release/mode-specific link behavior | Historical/release-specific; not automatically applicable to 13.x |
| **CS452549** | Windchill PDMLink 12.1 | Additional OptionSet, master/version, and option-choice relationships | Treat cautiously; described as unofficial/personal experience and outside normal Support scope |
| **CS355030** | Windchill PDMLink 11.1 to 13.0; WRS | Indicates no documented supported Java API for selected choices and describes a WRS NavigationCriteria workaround | Directly relevant to supported retrieval strategy within the stated range |
| **CS396803** | Windchill PDMLink 12.0 to 13.0 | Provides NavigationCriteria/WRS context for Variant Specification product structures | Directly relevant within the stated range |
| **CS393027, CS337095, CS355404** | Various releases | Query Builder references whose linked QML was not available in the retrieved article text | Not used as evidence for joins in this example |

Only concise summaries are included here. Authorized users should consult PTC Technical Support for the complete current article content and applicability.

---

## End-to-end selection path

```text
WTPart
  → VariantSpec
  → VariantSpecMaster
  → NavigationCriteria
  → ATONavigationFilter
  → ATONavigationFilterChoiceLink
  → ATOChoiceMaster
  → OptionChoiceMasterLink
  → ATOOption2
  → ATOOption2Master
```

The selected choices are represented through `ATONavigationFilterChoiceLink`. Option membership is resolved through `OptionChoiceMasterLink`. Master rows provide stable descriptive values such as the Variant Specification name and option name.

---

## Detailed relationship diagram

```mermaid
flowchart TD
    WP[WTPart\niteration row]
    VS[VariantSpec\nversion/iteration row]
    VSM[VariantSpecMaster\nname]
    NC[NavigationCriteria]
    NF[ATONavigationFilter]
    NFCL[ATONavigationFilterChoiceLink\nselected-choice link]
    CM[ATOChoiceMaster\nchoice number]
    OCML[OptionChoiceMasterLink\nchoice-to-option link]
    O[ATOOption2\noption version row]
    OM[ATOOption2Master\noption name]
    OS[OptionSet\noptional/article-specific]
    OSM[OptionSetMaster\narticle-specific]
    OSML[OptionSetMemberLink\narticle-specific]
    WPM[WTPartMaster\ninferred]

    WP -->|ida2a2 = ida3a10| VS
    VS -->|ida3masterreference = ida2a2| VSM
    VS -->|ida3d10 = ida2a2| NC
    NC -->|ida2a2 = ida3a4| NF
    NF -->|ida2a2 = ida3a5| NFCL
    NFCL -->|ida3b5 = ida2a2| CM
    CM -->|ida2a2 = ida3b5| OCML
    OCML -->|ida3a5 = ida2a2| O
    O -->|ida3masterreference = ida2a2| OM

    NF -. optional in CS473935 .->|ida3a6 = ida2a2| OS
    OS -. CS452549 only .->|ida3masterreference = ida2a2| OSM
    OSML -. CS452549 only .->|ida3a5 = ida2a2| OS
    OSML -. CS452549 only .->|ida3b5 = ida2a2| CM

    WP -. inferred; not used by cited query .->|ida3masterreference = ida2a2| WPM

    classDef documented fill:#e8f4ff,stroke:#1d70b8,color:#0b2239;
    classDef articleSpecific fill:#fff4d6,stroke:#b7791f,color:#3d2c00;
    classDef inferred fill:#f2e8ff,stroke:#805ad5,color:#24113d;

    class WP,VS,VSM,NC,NF,NFCL,CM,OCML,O,OM documented;
    class OS,OSM,OSML articleSpecific;
    class WPM inferred;
```

### Legend

- **Blue nodes / solid edges:** documented in the principal retrieved PTC article path.
- **Amber nodes / dotted edges:** article-specific, optional, or unofficial evidence that requires additional validation.
- **Purple node / dotted edge:** architectural inference, not established by the retrieved article joins.
- Cardinalities are intentionally omitted because the retrieved evidence does not establish them reliably.

---

## Join ledger

| # | Join predicate | Status | Evidence |
|---:|---|---|---|
| 1 | `wtpart.ida2a2 = variantspec.ida3a10` | Documented | CS473935 |
| 2 | `variantspec.ida3masterreference = variantspecmaster.ida2a2` | Documented | CS473935, CS328614 |
| 3 | `variantspec.ida3d10 = navigationcriteria.ida2a2` | Documented | CS473935 |
| 4 | `navigationcriteria.ida2a2 = atonavigationfilter.ida3a4` | Documented | CS473935, CS328614 |
| 5 | `atonavigationfilter.ida2a2 = atonavigationfilterchoicelink.ida3a5` | Documented | CS473935, CS328614 |
| 6 | `atochoicemaster.ida2a2 = atonavigationfilterchoicelink.ida3b5` | Documented | CS473935, CS328614 |
| 7 | `atochoicemaster.ida2a2 = optionchoicemasterlink.ida3b5` | Documented | CS473935, CS328614, CS452549 |
| 8 | `optionchoicemasterlink.ida3a5 = atooption2.ida2a2` | Documented | CS473935, CS328614, CS452549 |
| 9 | `atooption2.ida3masterreference = atooption2master.ida2a2` | Documented | CS473935, CS328614, CS452549 |
| A | `atonavigationfilter.ida3a6 = optionset.ida2a2` | Documented but marked optional | CS473935 |
| B | `optionset.ida3masterreference = optionsetmaster.ida2a2` | Article-specific / unofficial | CS452549 |
| C | `optionsetmemberlink.ida3a5 = optionset.ida2a2` | Article-specific / unofficial | CS452549 |
| D | `optionsetmemberlink.ida3b5 = atochoicemaster.ida2a2` | Article-specific / unofficial | CS452549 |
| E/F | `ChoiceMappableChoiceLink` path | Release/mode specific | CS328614, Windchill 11.0 |
| G | `atochoice.ida3masterreference = atochoicemaster.ida2a2` | Article-specific / unofficial | CS452549 |
| H | `wtpart.ida3masterreference = wtpartmaster.ida2a2` | Inferred, not used by the cited query | Architectural interpretation |

---

## Role of each object/table

| Object/table | Role in the path | Evidence status |
|---|---|---|
| `WTPart` | Starting part iteration associated with the Variant Specification | Documented |
| `VariantSpec` | Versioned Variant Specification row linked to the part, master, and NavigationCriteria | Documented |
| `VariantSpecMaster` | Supplies the Variant Specification master identity/name | Documented |
| `NavigationCriteria` | Connects the Variant Specification to its navigation/filter definition | Documented |
| `ATONavigationFilter` | Holds the navigation filter associated with the criteria | Documented |
| `ATONavigationFilterChoiceLink` | Links the filter to selected choice masters | Documented |
| `ATOChoiceMaster` | Master identity of a selected choice; the published query returns the choice number | Documented |
| `OptionChoiceMasterLink` | Links a choice master to an option version row | Documented |
| `ATOOption2` | Versioned option row | Documented |
| `ATOOption2Master` | Option master; the published query returns the option name | Documented |
| `OptionSet` | Optional association from the navigation filter in the principal article | Documented but optional/article-sensitive |
| `OptionSetMaster` | OptionSet master relationship | Article-specific / unofficial |
| `OptionSetMemberLink` | OptionSet membership relationship to choices | Article-specific / unofficial |
| `ChoiceMappableChoiceLink` | Alternative selection-link behavior described for Windchill 11.0 / another expression mode | Release/mode specific |
| `WTPartMaster` | Normal Windchill master relationship for WTPart, but not part of the retrieved article's selection query | Inferred |

---

## Documented facts, inferences, and open points

### PTC-documented in the retrieved evidence

- The principal join path from `WTPart` to `VariantSpec`, `NavigationCriteria`, selected choice masters, option rows, and option masters.
- The master/version relationships for `VariantSpec` and option objects.
- The use of link tables to resolve selected choices and their options.
- A WRS/NavigationCriteria route for obtaining choice selections when a documented supported Java API is unavailable.

### Architectural inferences

- `ida2a2` behaves as the row identifier targeted by the published joins, while `ida3...` columns behave as references. This is consistent across the cited joins, but the retrieved articles do not formally define the naming convention.
- The `WTPartMaster` relationship is normal Windchill architecture but is not needed by, or documented in, the principal selection query.
- Duplicate rows may occur when multiple versions/iterations satisfy joins and no latest-iteration filtering is applied. Validate this against the exact release and data.

### Open technical questions

- Whether a WRS Choice identifier maps directly to `ATOChoiceMaster.ida2a2` or another persisted row must be verified before correlating REST output with database results.
- The published SQL returns option names and choice numbers, but the retrieved evidence does not establish the column for the human-readable choice name.
- The appropriate link table can vary by expression mode and release. Confirm whether the target system uses `ATONavigationFilterChoiceLink`, `ChoiceMappableChoiceLink`, or another supported representation.
- Validate the effect of optional OptionSet relationships in the target release.

---

## Query logic summary

The principal documented query logic can be summarized as follows:

1. Identify the relevant `WTPart` iteration.
2. Locate the associated `VariantSpec`.
3. Resolve the `VariantSpecMaster` to identify the specification by name.
4. Follow the Variant Specification's `NavigationCriteria`.
5. Resolve the associated `ATONavigationFilter`.
6. Follow `ATONavigationFilterChoiceLink` to each selected `ATOChoiceMaster`.
7. Follow `OptionChoiceMasterLink` to the corresponding option version row.
8. Resolve `ATOOption2Master` to obtain the option name.

The complete SQL published by PTC is intentionally not reproduced here. Authorized users should consult the cited PTC Technical Support article for the original query and current applicability.

---

## Implementation approach comparison

### Direct SQL

**Appropriate for:** carefully controlled, read-only diagnostics or reporting where internal schema access is explicitly accepted.

**Risks:**

- depends on internal Windchill table and column structures;
- may change across releases or maintenance levels;
- can produce incorrect results without version/iteration handling;
- can bypass application semantics and access-control interpretation;
- is not an appropriate route for updating Windchill business data.

**Assessment:** useful as evidence and for diagnostics, but not the preferred integration/customization interface.

### QuerySpec / Persistence APIs

**Potential advantages:** application-level execution, Windchill transaction context, and an opportunity to use supported public classes where such classes and relationships are documented.

**Limitations:** database knowledge does not automatically translate into a supported Java object model. The retrieved evidence does not establish a documented supported Java API for selected choices.

**Assessment:** use only when every required class/relationship is supported and validated for the target release. Do not invent an API based solely on table names.

### WRS / NavigationCriteria

**Advantages:** aligns with the retrieved PTC guidance for accessing Variant Specification navigation criteria and choice values; better suited to upgrade-resilient application integration than direct table access.

**Considerations:** verify the exact WRS resource, Windchill release, access permissions, payload shape, pagination, and identifier mapping.

**Assessment:** preferred when the documented endpoint and payload satisfy the requirement.

---

## Solution Architect recommendation

1. **Prefer WRS / NavigationCriteria** for application integration or reusable customization when it delivers the required selected-choice information for the target Windchill release.
2. Use the database relationship model only for **read-only diagnostics, reporting, or evidence-based investigation**, and validate every relationship against the exact release/schema.
3. Do not perform direct database writes.
4. Do not assume that table relationships imply a supported Java API.
5. Confirm expression mode, OptionSet behavior, version/iteration filtering, and choice identifier mapping before implementation.
6. Test with representative Variant Specifications, including multiple revisions, different expression modes, empty selections, and option-set overrides.

This recommendation prioritizes **PTC alignment, upgradeability, security, maintainability, and minimum sustainable customization**.

---

## Verification guidance

Validate the design in a non-production environment:

- confirm the exact Windchill maintenance release and CPS;
- retrieve a known Variant Specification through the proposed supported route;
- compare selected Choice IDs/values with the Windchill UI;
- validate option-to-choice mapping;
- test Variant Specifications with multiple revisions/iterations;
- test different expression modes;
- confirm access-control behavior with representative user roles;
- measure performance for realistic volumes;
- compare read-only diagnostic query results with the supported API/WRS response;
- document any release-specific deviations.

---
