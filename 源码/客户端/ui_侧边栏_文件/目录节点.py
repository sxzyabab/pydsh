from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy import threading
lazy from threading import Thread as 线程

__all__=['目录节点']

class 线程工具:
    '等目录节点上的工作线程结束'

    @staticmethod
    def 等(线:线程|None):
        '等这条线程结束。当前线程不自己等自己'
        if 线 is None or 线 is threading.current_thread():
            return
        线.join()

class 目录节点:
    '文件面板里一个展开目录的监视与读取'
    def __init__(自身,路径:str,加载:可调用,监视:可调用,失败:可调用,还原:object=None):
        '路径是绝对路径。关闭会停掉这一支'
        自身.路径=路径
        自身.加载=加载
        自身.监视=监视
        自身.失败=失败
        自身.子节点={}
        自身.任务=None
        自身.在读=None
        自身.脏=False
        自身.已初始化=False
        自身.自动=True
        自身.还原=list(还原 or ())

    def 打开(自身)->目录节点:
        '开始观察。准备好之后会做第一次列举'
        if 自身.任务 is None:
            自身.任务=线程(target=自身.跟随,daemon=True)
            自身.任务.start()
        return 自身

    def 查找(自身,路径:str)->目录节点|None:
        '在这一支里找仍打开的目录。没有则 None'
        if 路径==自身.路径:
            return 自身
        for 子 in 自身.子节点.values():
            命中=子.查找(路径)
            if 命中 is not None:
                return 命中
        return None

    def 设展开(自身,展开表:list|tuple):
        '更新还没列完的目录要恢复的展开表'
        自身.还原=list(展开表)
        for 子 in 自身.子节点.values():
            子.设展开(展开表)

    def 展开(自身,路径:str,还原:object=None)->目录节点:
        '打开一个直接子目录'
        子=自身.子节点.get(路径)
        if 子 is None:
            子=目录节点(路径,自身.加载,自身.监视,自身.失败,还原 or ())
            子.自动=自身.自动
            自身.子节点[路径]=子
        return 子.打开()

    def 折叠(自身,路径:str):
        '去掉子目录，并等它的读取和监视结束'
        自身.还原=[项 for 项 in 自身.还原 if 项!=路径 and not 项.startswith(路径+'/')]
        子=自身.子节点.pop(路径,None)
        if 子 is not None:
            子.关闭()

    def 设自动(自身,启用:bool):
        '改这一支是否自动重读。不结束监视'
        自身.自动=启用
        if 启用 and 自身.脏:
            自身.刷新()
        for 子 in list(自身.子节点.values()):
            子.设自动(启用)

    def 刷新(自身)->线程:
        '排一次重读。已经在读就并进同一次'
        自身.脏=True
        if 自身.在读 is None:
            自身.在读=线程(target=自身.读取,daemon=True)
            自身.在读.start()
        return 自身.在读

    def 刷新树(自身)->线程:
        '重读这一级，再重读仍打开的下级'
        线=自身.刷新()
        def 随后(本线:线程=线):
            '本级列完再列仍打开的子目录'
            线程工具.等(本线)
            for 子 in list(自身.子节点.values()):
                线程工具.等(子.刷新树())
        线=线程(target=随后,daemon=True)
        线.start()
        return 线

    def 关闭(自身):
        '关掉子目录'
        子表=list(自身.子节点.values())
        自身.子节点.clear()
        for 子 in 子表:
            子.关闭()

    def 跟随(自身):
        '跟着监视。有变化就重读。不支持监视时仍做第一次列举'
        try:
            for _事件 in 自身.监视(自身.路径):
                自身.脏=True
                if not 自身.已初始化 or 自身.自动:
                    自身.刷新()
        except Exception as 错误:
            if not 自身.已初始化:
                线程工具.等(自身.刷新())
            #工作区文件把「不支持监视」收成远程错误的这个码，其余才是失败
            if 'code' in 错误.__dict__ and 错误.code=='workspace-file/watch-unsupported':
                return
            自身.失败(自身.路径,错误)

    def 读取(自身):
        '列这一级。脏了且仍自动则再列。消失的子目录关掉，展开表里的子目录打开'
        try:
            while True:
                自身.脏=False
                层级=自身.加载(自身.路径)
                if 层级 is None:
                    return
                自身.已初始化=True
                根=re.sub(r'[/\\]+$','',自身.路径)
                目录=set()
                for 条目 in 层级['entries']:
                    if 条目['type']=='directory':
                        目录.add(根+'/'+条目['name'])
                for 路径 in list(自身.子节点.keys()):
                    if 路径 not in 目录:
                        自身.折叠(路径)
                for 路径 in 目录:
                    if 路径 in 自身.还原:
                        自身.展开(路径,自身.还原)
                自身.还原=[]
                if not (自身.脏 and 自身.自动):
                    return
        finally:
            自身.在读=None
