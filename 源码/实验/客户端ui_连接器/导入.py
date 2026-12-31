'''读取导入会用到的那几个配置文件，并决定表单能收下每台服务器的哪一部分。'''
from __future__ import annotations
lazy import re

lazy from . import 导入_claude,导入_codex

__all__=['适配器表','表达式模式']

#按扫描给出文件的顺序排的适配器
适配器表=(导入_codex.适配器,导入_claude.适配器)
表达式模式=re.compile(r'\$\{[^}]*\}')
