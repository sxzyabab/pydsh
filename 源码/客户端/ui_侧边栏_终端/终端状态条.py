'把模型快照收成状态条说明'
from __future__ import annotations
from .终端屏幕 import 样式模块#data-dsh-css 标识

__all__=['归纳状态']

def 归纳状态(状态:dict)->tuple:
    '没有进程信息时信息为 None。只读指已连上但这一页不能写'
    #阶段和进程状态收成一句状态文
    阶段=状态['phase']
    信息=状态.get('info')
    状态文=None
    if 阶段=='idle' or 阶段=='loading':
        状态文='正在读取终端环境…'
    elif 阶段=='creating':
        状态文='正在启动…'
    elif 阶段=='connecting':
        状态文='正在连接…'
    elif 阶段=='disconnected':
        状态文='连接已断开。'
    elif 信息 is not None and 信息['state']=='exited':
        退出码=信息.get('exitCode')
        if 退出码 is None:
            退出码='—'
        状态文='进程已退出（'+str(退出码)+'）'
    elif 信息 is not None and 信息['state']=='failed':
        状态文='不可用'
    elif 阶段=='closed':
        状态文='终端已关闭。'
    #结束、可重试和只读在状态文之后再判，断开时不把问题当错误
    结束=阶段=='closed' or (信息 is not None and 信息['state']=='exited')
    可重试=(not 结束) and (阶段=='failed' or 阶段=='disconnected')
    运行中=False
    if 信息 is not None and 阶段=='connected' and 信息['state']=='running':
        运行中=True
    只读=运行中 and not 状态['writable']
    错误=None
    if 阶段!='disconnected':
        问题=状态.get('issue')
        if 问题 is not None:
            if 问题=='recoveryFailed':
                错误='恢复终端失败。'
            elif 问题=='inputFull':
                错误='输入缓冲区已满，请重新连接后重试。'
            elif 问题=='cleanupFailed':
                错误='终端未能结束。'
            elif 问题=='missingTerminal':
                错误='此终端已不存在，请新建终端。'
            elif 问题=='attachmentEnded':
                错误='终端连接已结束，请重新连接。'
            elif 问题=='invalidOutput':
                错误='终端画面传输异常，请重新连接。'
            elif 问题=='terminalLimit':
                错误='终端数量已达上限，请关闭不用的终端后重试。已退出的终端也计入数量。'
            else:
                错误=问题
        elif 状态.get('error') is not None:
            错误=状态['error']
        elif 信息 is not None and 信息.get('error') is not None:
            错误=信息['error']
    return 阶段,状态文,结束,可重试,只读,信息,错误
