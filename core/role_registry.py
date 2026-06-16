"""
role_registry.py — GSAI 20職銜 → Notion page_id mapping

This file IS the single source of truth for role→page_id mapping.
NO path-based routing. NO folder names. NO UI concepts.
Only page_id (Notion block-level identity).

Notion structure:
GSAI-Agent (36aee335...)
├── 一、核心戰略與營運指揮 (372ee335-6a9e-81ce...)
│   ├── AI 專案管理總經理 (372ee335-6a9e-8145...)
│   ├── AI 整合總監 (372ee335-6a9e-8122...)
│   ├── AI 總顧問 (372ee335-6a9e-81a0...)
│   └── AI 執行總監 (372ee335-6a9e-81bd...)
├── 二、基礎建設、資產與風控 (372ee335-6a9e-8162...)
│   ├── AI 募資總監 (372ee335-6a9e-814e...)
│   ├── AI 法律顧問 (372ee335-6a9e-81cc...)
│   └── AI 硬體總監 (372ee335-6a9e-8195...)
├── 三、土地、空間與實體開發 (372ee335-6a9e-81ae...)
│   ├── AI 都更總監 (372ee335-6a9e-8165...)
│   └── AI 都更執行總監 (372ee335-6a9e-81d1...)
├── 四、傳統文化、民俗與身心靈 (372ee335-6a9e-8191...)
│   ├── AI 太極拳總教練 (372ee335-6a9e-818b...)
│   ├── AI 氣功總教練 (372ee335-6a9e-81ef...)
│   ├── AI 命理總監 (372ee335-6a9e-810f...)
│   └── AI 宗教哲學總顧問 (372ee335-6a9e-81e4...)
├── 五、醫療、教育與文教鑑定 (372ee335-6a9e-8190...)
│   ├── AI 總醫師 (372ee335-6a9e-81bd...)
│   ├── AI 總教官 (372ee335-6a9e-8165...)
│   └── AI 文物鑑識總監 (372ee335-6a9e-8159...)
├── 六、音樂、藝術與文化傳播 (372ee335-6a9e-81d6...)
│   ├── AI 音樂教學總監 (372ee335-6a9e-818a...)
│   └── AI 音樂鑑定總監 (372ee335-6a9e-81ab...)
├── 七、行銷宣傳與外部對接 (372ee335-6a9e-8177...)
│   ├── AI 宣傳總執行 (372ee335-6a9e-8152...)
│   └── AI 宣傳總顧問 (372ee335-6a9e-810a...)
└── test-role-directory (372ee335-6a9e-81dc...)

Created: 2026-06-01 14:51 (Asia/Taipei)
"""

ROLE_REGISTRY = {
    # ── Layer name: ID ──────────────────────────────────────────────
    # Category page IDs (for reference, not used by router)
    "CAT_CORE_STRATEGY":    "372ee335-6a9e-81ce-a1b9-db4b63646fa6",
    "CAT_INFRASTRUCTURE":   "372ee335-6a9e-8162-a46b-c0d7bfadcdbf",
    "CAT_URBAN_RENEWAL":    "372ee335-6a9e-81ae-8e6f-f2473d4b19d8",
    "CAT_TRADITIONAL":      "372ee335-6a9e-8191-b801-e996224cbd3b",
    "CAT_MEDICAL_EDU":      "372ee335-6a9e-8190-817d-d9ad5023e651",
    "CAT_MUSIC":            "372ee335-6a9e-81d6-994c-cba38ab947ba",
    "CAT_MARKETING":        "372ee335-6a9e-8177-a686-e13365a0cbba",

    # ── Role code → page_id ─────────────────────────────────────────
    "AI_PM_1":              "372ee335-6a9e-8145-a9e9-ee2d3a63db40",
    "AI_INTEGRATION_2":     "372ee335-6a9e-8122-b247-cde341bedeb0",
    "AI_ADVISOR_3":         "372ee335-6a9e-81a0-bfa5-f8f1dac81201",
    "AI_EXEC_DIRECTOR_4":   "372ee335-6a9e-81bd-a655-ef3f04e609d9",
    "AI_MEDICAL_5":         "372ee335-6a9e-81bd-b621-f667afa51a7e",
    "AI_INSTRUCTOR_6":      "372ee335-6a9e-8165-901b-d9cc5f3e669a",
    "AI_MARKETING_EXEC_7":  "372ee335-6a9e-8152-8dd0-e878278ed4ca",
    "AI_MARKETING_ADVISOR_8": "372ee335-6a9e-810a-8e9c-f692629d789a",
    "AI_LEGAL_9":           "372ee335-6a9e-81cc-96f1-e6cf2f292bdb",
    "AI_CULTURE_10":        "372ee335-6a9e-8159-a700-f10e34df316c",
    "AI_MUSIC_EDU_11":      "372ee335-6a9e-818a-80f3-eb69ad0702da",
    "AI_MUSIC_EVAL_12":     "372ee335-6a9e-81ab-98aa-eaa40d7f69b7",
    "AI_TAI_CHI_13":        "372ee335-6a9e-818b-9bf7-f9675b62c540",
    "AI_QIGONG_14":         "372ee335-6a9e-81ef-ae3a-e8966e11fd65",
    "AI_FORTUNE_15":        "372ee335-6a9e-810f-ab48-d72101798678",
    "AI_CFO_16":            "372ee335-6a9e-814e-9b03-e9d1fd387693",
    "AI_URBAN_DIRECTOR_17": "372ee335-6a9e-8165-8842-cc281470590b",
    "AI_URBAN_EXEC_18":     "372ee335-6a9e-81d1-9fbb-f96b7cbaa7da",
    "AI_PHILOSOPHY_19":     "372ee335-6a9e-81e4-a0db-f0037d4a3667",
    "AI_HARDWARE_20":       "372ee335-6a9e-8195-876f-fbb6040cd9f1",

    # ── Special pages ───────────────────────────────────────────────
    "GSAI_AGENT_MAIN":      "36aee335-6a9e-815a-9d08-f0cb8060eb12",
}


def get_page_id(role_code: str) -> str | None:
    """Resolve role code to Notion page_id. Returns None if unknown."""
    return ROLE_REGISTRY.get(role_code)


def resolve_category(role_code: str) -> str | None:
    """Return the category page_id for a role code."""
    # Map each role to its parent category
    cat_map = {
        "AI_PM_1": "CAT_CORE_STRATEGY",
        "AI_INTEGRATION_2": "CAT_CORE_STRATEGY",
        "AI_ADVISOR_3": "CAT_CORE_STRATEGY",
        "AI_EXEC_DIRECTOR_4": "CAT_CORE_STRATEGY",
        "AI_MEDICAL_5": "CAT_MEDICAL_EDU",
        "AI_INSTRUCTOR_6": "CAT_MEDICAL_EDU",
        "AI_CULTURE_10": "CAT_MEDICAL_EDU",
        "AI_MARKETING_EXEC_7": "CAT_MARKETING",
        "AI_MARKETING_ADVISOR_8": "CAT_MARKETING",
        "AI_LEGAL_9": "CAT_INFRASTRUCTURE",
        "AI_MUSIC_EDU_11": "CAT_MUSIC",
        "AI_MUSIC_EVAL_12": "CAT_MUSIC",
        "AI_TAI_CHI_13": "CAT_TRADITIONAL",
        "AI_QIGONG_14": "CAT_TRADITIONAL",
        "AI_FORTUNE_15": "CAT_TRADITIONAL",
        "AI_PHILOSOPHY_19": "CAT_TRADITIONAL",
        "AI_CFO_16": "CAT_INFRASTRUCTURE",
        "AI_URBAN_DIRECTOR_17": "CAT_URBAN_RENEWAL",
        "AI_URBAN_EXEC_18": "CAT_URBAN_RENEWAL",
        "AI_HARDWARE_20": "CAT_INFRASTRUCTURE",
    }
    cat_key = cat_map.get(role_code)
    return ROLE_REGISTRY.get(cat_key) if cat_key else None


# ── CLI test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        code = sys.argv[1]
        pid = get_page_id(code)
        cid = resolve_category(code)
        print(f"{code} => page_id={pid}")
        print(f"     category_id={cid}")
    else:
        for code, pid in sorted(ROLE_REGISTRY.items()):
            if code.startswith("AI_"):
                print(f"{code:30s} {pid}")
        print(f"\nTotal roles: {sum(1 for k in ROLE_REGISTRY if k.startswith('AI_'))}")
