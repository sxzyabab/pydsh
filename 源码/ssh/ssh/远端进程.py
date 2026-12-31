'远端进程表：从启动预留到进程范围静止，拥有 TLS-PSK 端点与清理'
from __future__ import annotations
lazy import os,threading,uuid
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 聚合错误
lazy from .异常 import ssh错误
lazy from .模式 import 启动模式
lazy from .远端端点 import 清理盒,进程记录,端点工具,建立端点
lazy from .远端启动 import 启动一次
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['端点工具','收集输出转发','远端进程']

class 远端进程:
    '从预留到范围静止的远端进程表'
    def __init__(自身,上下文:上下文,套接字根:str,上限:int,准备毫秒:int):
        '记下上下文、套接字根、句柄上限与准备超时'
        自身.上下文=上下文
        自身.套接字根=套接字根
        自身.上限=上限
        自身.准备毫秒=准备毫秒
        自身.记录={}
        自身.完成缓存={}#保留原始失败，迟到的完成请求还要读到
        自身.清理表=[]
        自身._关闭中=False

    def 准备(自身,原始:object)->dict:
        '成功返回预留 id 与已认证流坐标；容量不足、请求非法或准备失败则抛出'
        if len(自身.记录)>=自身.上限:
            raise ssh错误('SSH 进程容量不可用')
        请求=启动模式(原始)
        标识=str(uuid.uuid4())
        目录=os.path.join(自身.套接字根,标识)
        记录=进程记录(请求,目录,{},threading.Event())
        自身.记录[标识]=记录
        #目录或监听失败时先放开准备门，再放掉预留，最后仍抛原来的错误
        try:
            os.mkdir(目录)
            if 请求.终端 is None:
                名表=['stdout','stderr']
                输入输出=请求.标准流
                if 输入输出 is not None and 输入输出.标准输入=='pipe':
                    名表.append('stdin')
                if 输入输出 is not None and 输入输出.控制=='pipe':#control 是 fd 7
                    名表.append('control')
            else:
                名表=['terminal']
            for 流名 in 名表:
                记录.端点表[流名]=建立端点(os.path.join(目录,流名),自身.准备毫秒)
        except BaseException as 错误:
            记录.准备门.set()
            try:
                自身.释放(标识)
            except Exception:#释放失败也要让准备错误先出去
                pass
            raise 错误
        记录.准备门.set()
        流表={}
        for 流名,端点 in 记录.端点表.items():
            流表[流名]={'path':端点.路径,'capability':端点.能力}
        return {'id':标识,'streams':流表}

    def 启动(自身,标识:str)->dict:
        'PTY 请求返回 pid。调用线程等到通道认证并启动。成功返回 {} 或 {pid}'
        记录=自身.获取记录(标识)
        if 记录.启动门 is not None:
            raise ssh错误('已经请求过启动 SSH 进程')
        记录.启动门=threading.Event()
        记录.完成门=threading.Event()
        try:
            for 端点 in 记录.端点表.values():
                端点.连接门.wait()
                if 端点.连接错误 is not None:
                    raise 端点.连接错误
            启动一次(自身,标识,记录)
            终端=记录.终端
            return {} if 终端 is None else {'pid':终端.进程号}
        except Exception as 错误:
            记录.启动错误=错误
            记录.完成错误=错误
            记录.完成门.set()
            try:
                自身._失败收尾(标识,记录)
            except Exception as 收尾错误:#收尾失败不能盖住启动错误
                自身.上下文.日志.警告(f'SSH 进程收尾失败：{收尾错误}')
            raise 错误
        finally:
            记录.启动门.set()

    def _读完成盒(自身,结果盒:清理盒)->object:
        '有错误就抛出，否则返回完成值'
        if 结果盒.错误 is not None:
            raise 结果盒.错误
        return 结果盒.值

    def 完成(自身,标识:str)->object:
        '调用线程等到完成观察。启动或进程失败时抛出原来的错误'
        if 标识 in 自身.完成缓存:
            return 自身._读完成盒(自身.完成缓存[标识])
        try:
            记录=自身.获取记录(标识)
        except ssh错误:#记录可能刚被记住完成摘走
            if 标识 in 自身.完成缓存:
                return 自身._读完成盒(自身.完成缓存[标识])
            raise
        if 记录.启动门 is None:
            raise ssh错误('SSH 进程尚未启动')
        记录.启动门.wait()
        if 记录.启动错误 is not None:
            raise 记录.启动错误
        记录.完成门.wait()
        if 标识 in 自身.完成缓存:
            return 自身._读完成盒(自身.完成缓存[标识])
        if 记录.完成错误 is not None:
            raise 记录.完成错误
        return 记录.完成值

    def 等待(自身,标识:str)->bool:
        '返回进程范围是否已空'
        if 标识 in 自身.完成缓存:
            return True
        记录=自身.获取记录(标识)
        if 记录.启动门 is not None:
            记录.启动门.wait()
            if 记录.启动错误 is not None:
                raise 记录.启动错误
        if 记录.普通 is not None:
            return 记录.普通.等待退出()
        if 记录.终端 is not None:
            终端=记录.终端
            终端.完成.wait()
            if 终端.退出错误 is not None:
                raise 终端.退出错误
            return True
        raise ssh错误('SSH 进程没有启动')

    def 终止(自身,标识:str):
        '调用线程等到进程自己结束。不发终止，不关套接字'
        if 标识 in 自身.完成缓存:
            return None
        记录=自身.获取记录(标识)
        if 记录.启动门 is not None:
            记录.启动门.wait()
            if 记录.启动错误 is not None:
                raise 记录.启动错误
        if 记录.普通 is not None:
            记录.普通.等待退出()
            return None
        if 记录.终端 is not None:
            终端=记录.终端
            终端.完成.wait()
            if 终端.退出错误 is not None:
                raise 终端.退出错误
            if 记录.请求.终端 is not None and 记录.请求.终端.观测命令活动 is True and 记录.完成门 is not None:
                自身._记住完成(标识,记录)#shell 活动由客户端回收，退出后才记住
            return None
        return None

    def 终端操作(自身,标识:str,操作:str,写入内容:object=None)->object:
        '对预留拥有的终端操作。成功返回线结果；预留未知、无终端或信号非法则抛出'
        终端=自身.获取记录(标识).终端
        if 终端 is None:
            raise ssh错误('SSH 句柄并不拥有终端')
        if 操作=='signal':
            return None#信号不投到前台
        if 操作=='write':
            终端.写入(写入内容 if isinstance(写入内容,str) else str(写入内容))
            return None
        if 操作=='inspect':
            前台=终端.检查前台()
            return None if 前台 is None else 前台.转字典()
        if 操作=='activity':
            return 终端.检查活动().转字典()
        raise ssh错误('需要终端操作')

    def 调整终端尺寸(自身,标识:str,列数:int,行数:int)->object:
        '本地提供方接受尺寸后返回。预留未知或无终端则抛出'
        终端=自身.获取记录(标识).终端
        if 终端 is None:
            raise ssh错误('SSH 句柄并不拥有终端')
        return 终端.调整尺寸(列数,行数)

    def 关闭(自身):
        '等到已有进程自己结束，并等到清理做完。不发终止，不关套接字。失败聚合成一条抛出'
        if 自身._关闭中:
            return None
        自身._关闭中=True
        失败列表=[]
        def 记录失败(错误:object):
            '某个等待或清理失败，记下不重复的错误'
            if not any(错误 is 已有 for 已有 in 失败列表):#同一个对象只记一次
                失败列表.append(错误)
        for 标识 in list(自身.记录.keys()):
            记录=自身.记录.get(标识)
            if 记录 is None:
                continue
            for 端点 in 记录.端点表.values():
                端点.连接门.wait()
            try:
                自身.终止(标识)
            except Exception as 错误:
                记录失败(错误)
        for 结果盒 in list(自身.清理表):
            结果盒.门.wait()
            if 结果盒.错误 is not None:
                记录失败(结果盒.错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'SSH 远端进程清理失败')
        return None

    def 释放(自身,标识:str)->object:
        '等进程自己结束后关端点并删目录。重复调用等到同一次释放结束；预留未知则抛出'
        记录=自身.获取记录(标识)
        if 记录.释放 is not None:
            记录.释放.门.wait()
            if 记录.释放.错误 is not None:
                raise 记录.释放.错误
            return 记录.释放.值
        结果盒=清理盒(threading.Event(),None,None)
        记录.释放=结果盒#先登记，并发的释放去等这一次
        自身.清理表.append(结果盒)
        try:
            结果盒.值=自身._释放体(标识,记录)
        except Exception as 错误:
            结果盒.错误=错误
            raise
        finally:
            if 结果盒 in 自身.清理表:
                自身.清理表.remove(结果盒)
            结果盒.门.set()
        return 结果盒.值

    def _释放体(自身,标识:str,记录:进程记录):
        '等准备与启动落定，等进程自己结束，再关端点并删目录'
        import shutil
        if 记录.准备门 is not None:
            记录.准备门.wait()#失败也继续关端点
        if 记录.启动门 is not None:
            记录.启动门.wait()
        if 记录.普通 is not None:
            记录.普通.等待退出()
        if 记录.终端 is not None:
            终端=记录.终端
            终端.完成.wait()
            if 终端.退出错误 is not None:
                raise 终端.退出错误
        for 端点 in 记录.端点表.values():
            端点工具.关闭端点(端点)
        if 标识 in 自身.记录:
            del 自身.记录[标识]
        shutil.rmtree(记录.目录,ignore_errors=True)

    def 获取记录(自身,标识:str)->进程记录:
        '未知或过期则拒绝'
        记录=自身.记录.get(标识)
        if 记录 is None:
            raise ssh错误('未知或已过期的 SSH 进程句柄')
        return 记录

    def _失败收尾(自身,标识:str,记录:进程记录):
        '等进程自己结束，再记住完成'
        if 记录.普通 is not None:
            记录.普通.等待退出()
        if 记录.终端 is not None:
            终端=记录.终端
            终端.完成.wait()
            if 终端.退出错误 is not None:
                raise 终端.退出错误
        自身._记住完成(标识,记录)

    def _记住完成(自身,标识:str,记录:进程记录)->object:
        '仍是本记录且未释放才记住。调用线程等到端点清理完成'
        if 自身.记录.get(标识) is not 记录 or 记录.释放 is not None:
            return None
        自身.完成缓存[标识]=清理盒(值=记录.完成值,错误=记录.完成错误)
        if len(自身.完成缓存)>自身.上限*4:#按插入序丢掉最旧的
            最旧=next(iter(自身.完成缓存))
            del 自身.完成缓存[最旧]
        del 自身.记录[标识]
        return 自身._跟踪清理(自身._完成清理,记录)

    def _完成清理(自身,记录:进程记录):
        '关端点，再删目录'
        import shutil
        for 端点 in 记录.端点表.values():
            端点工具.关闭端点(端点)
        shutil.rmtree(记录.目录,ignore_errors=True)

    def _跟踪清理(自身,工作:可调用,*位置参数:object)->object:
        '执行清理，并在它结束后从清理表摘掉'
        结果盒=清理盒(threading.Event(),None,None)
        自身.清理表.append(结果盒)
        try:
            结果盒.值=工作(*位置参数)
            return 结果盒.值
        except Exception as 错误:
            结果盒.错误=错误
            raise
        finally:
            if 结果盒 in 自身.清理表:
                自身.清理表.remove(结果盒)
            结果盒.门.set()
