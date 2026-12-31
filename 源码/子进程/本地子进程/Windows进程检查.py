'Windows 进程表：用 tasklist 枚举，用 taskkill 收树。没有 POSIX 进程组'
from __future__ import annotations
lazy from subprocess import run as 同步跑,DEVNULL
lazy from .进程检查 import 进程身份,Posix进程快照,进程状态
lazy from .异常 import 本地子进程错误

def 读取Windows进程表()->list:
    '一次 tasklist 快照。失败则抛'
    try:
        完成=同步跑(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,encoding='utf-8',errors='replace')
    except OSError as 错误:
        raise 本地子进程错误(f'无法检查进程：{错误}')
    if 完成.returncode!=0:
        raise 本地子进程错误('无法检查进程：tasklist 失败')
    行列表=[]
    for 行 in 完成.stdout.splitlines():
        if 行.strip()=='':
            continue
        段=行.split('","')
        if len(段)<2:
            continue
        名=段[0].strip('"')
        try:
            进程号=int(段[1].strip('"'))
        except ValueError:
            continue
        行列表.append(进程状态(进程号,0,None,None,None,None,None,名))
    return 行列表

class Windows进程检查器:
    'Windows：壳进程号充当伪前台组，信号走 taskkill 树'
    def 前台进程组(自身,命令解释器进程标识:int)->int:
        '壳进程号就是伪组号'
        return 命令解释器进程标识

    def 是否在等标准输入(自身,进程组号:int,命令解释器进程标识:int)->bool:
        'Windows 不采样等待'
        return False

    def 是否存活(自身,身份:进程身份)->bool:
        '表里还有同一进程号'
        for 行 in 读取Windows进程表():
            if 行.进程号==身份.pid:
                return True
        return False

    def 快照(自身)->Posix进程快照:
        '一次进程表观察'
        return Posix进程快照(读取Windows进程表(),True)

    def 信号组(自身,进程组号:int,信号:object):
        '按树结束'
        同步跑(['taskkill','/PID',str(进程组号),'/T','/F'],stdout=DEVNULL,stderr=DEVNULL)

    def 信号进程(自身,身份:进程身份,信号:object):
        '按进程号结束'
        if 自身.是否存活(身份):
            自身.信号组(身份.pid,信号)
