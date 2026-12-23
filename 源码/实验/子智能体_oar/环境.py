'环境移除把共享凭证政策翻译成 OAR 的覆盖接口'
from __future__ import annotations
import os
from ...子进程.子进程 import 擦洗父环境

__all__=['环境覆盖']

def 环境覆盖(额外:dict)->dict:
    '只留下擦洗移除、变化的代理值和显式设置，保留原生移除'
    擦洗后环境=擦洗父环境()
    覆盖={}
    for 环境名 in list(os.environ.keys()):
        if 环境名 not in 擦洗后环境:
            覆盖[环境名]=None
    for 环境名,环境值 in 擦洗后环境.items():
        if os.environ.get(环境名)!=环境值:
            覆盖[环境名]=环境值
    结果=dict(覆盖)
    结果.update(额外)
    return 结果
