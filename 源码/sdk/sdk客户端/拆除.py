'本文件对应上游 dispose.ts：关标准输入，温和终止，强制终止，每步都有上限，只有进程真的退出才算拆除完成'
import subprocess,sys#超时异常的来源与平台判定
from .异常 import SDK拆除错误

__all__=['拆除运行时进程']

def 是否限内退出(子进程,上限毫秒):
    '等到退出返回真；超时返回假。超时只表示没等到，进程可能还在，调用方必须继续升级'
    try:
        子进程.wait(timeout=上限毫秒/1000.0)
    except subprocess.TimeoutExpired:
        return False
    return True

def 拆除运行时进程(子进程,宽限,平台=None):
    '关标准输入后按 温和终止 到 强制终止 逐级升级。宽限是 dict，键与上游 disposeRuntimeProcess 同名'
    平台名=sys.platform if 平台 is None else 平台
    if 子进程.poll() is not None:#已经退出，没有可收割的东西
        return
    #第一步关标准输入让运行时收尾。对端已退出时 close 抛 OSError，与等到退出同一结论，直接返回
    if 子进程.stdin is not None:
        try:
            子进程.stdin.close()
        except OSError:
            return
    if 是否限内退出(子进程,宽限['disposeEofGraceMs']):
        return
    #第二步，POSIX 先给一次可捕获的温和终止；Windows 的信号语义就是强制结束，直接进第三步
    if 平台名!='win32':
        子进程.terminate()
        if 是否限内退出(子进程,宽限['disposeGraceMs']):
            return
    #第三步，强制结束，再在确认宽限里等退出边缘。等不到就抛，绝不把超时当成已停止
    子进程.kill()
    if 是否限内退出(子进程,宽限['disposeGraceMs']):
        return
    raise SDK拆除错误(f'运行时进程在强制结束后的 {宽限["disposeGraceMs"]}ms 内没有退出')
