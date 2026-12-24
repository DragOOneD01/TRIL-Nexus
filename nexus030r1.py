"""NEXUS-030R1: Native Causal Consequence Reasoning + Domain-Agnostic Bilingual Translator.

Fixes the Unit4 digit-splitting copy-target bug from NEXUS-030 without editing any prior file.
"""

import nexus030 as base
import nexus030r1_curriculum as cur_r1


base.NAME = 'NEXUS-030R1-CAUSAL-CONSEQUENCE'
base.SOURCES = (
    'nexus030r1.py', 'nexus030r1_curriculum.py',
    'nexus030.py', 'nexus030_contract.py', 'nexus030_causal_knowledge.json',
)
base.curriculum.build_datasets_030 = cur_r1.build_datasets_030r1


if __name__ == '__main__':
    raise SystemExit(base.main())
