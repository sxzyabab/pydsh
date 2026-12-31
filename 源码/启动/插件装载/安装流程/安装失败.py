'按退出方式与输出尾部分类一次失败的 pip 运行'
from __future__ import annotations
lazy import re

__all__=['安装失败工具']

#日志模式按判定顺序：具体码先于泛网络族
日志种类表=[
    ('build-blocked',re.compile(r'error: subprocess-exited-with-error|Failed building wheel|requires a build',re.ASCII)),
    ('not-found',re.compile(r'Could not find a version that satisfies|No matching distribution found for|ERROR: No matching distribution',re.ASCII)),
    ('no-matching-version',re.compile(r'No matching distribution found for|from versions:',re.ASCII)),
    ('disk-full',re.compile(r'\bENOSPC\b|No space left on device',re.IGNORECASE|re.ASCII)),
    ('permission',re.compile(r'\bEACCES\b|\bEPERM\b|Permission denied',re.IGNORECASE|re.ASCII)),
    ('integrity',re.compile(r'THESE PACKAGES DO NOT MATCH THE HASHES|HashMismatch|is not a valid wheel filename',re.ASCII)),
    ('network',re.compile(r'Temporary failure in name resolution|Connection refused|Connection reset|Read timed out|timed out|SSLError|NewConnectionError|Max retries exceeded|Failed to establish a new connection',re.ASCII)),
]

class 安装失败工具:
    '一次失败 pip 运行的分类'
    @staticmethod
    def 分类安装失败(事实:dict)->str:
        '分类一次失败运行；事实是 dict，含 log 与可选 cause、timedOut'
        if 事实.get('timedOut') is True:
            return 'timeout'
        原因=事实.get('cause')
        if isinstance(原因,FileNotFoundError) or getattr(原因,'errno',None)==2 or getattr(原因,'winerror',None)==2:
            return 'pip-missing'
        日志=事实['log'] if 'log' in 事实 else ''
        for 种类,模式 in 日志种类表:
            if 模式.search(日志) is not None:
                return 种类
        return 'unknown'
