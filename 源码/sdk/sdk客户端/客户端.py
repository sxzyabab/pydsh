'本文件对应上游 client.ts：拥有运行时子进程，在标准输入输出上讲 SDK 协议的 JSON-RPC，把服务端通知扇出给订阅，并按拆除阶梯收尾'
from __future__ import annotations
lazy import os,subprocess,sys
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections import deque as 双端队列
lazy from concurrent.futures import Future as 未来
lazy from threading import Lock as 互斥锁
lazy from ...工具.线程调度 import 线程调度器
lazy from ...工具.主目录路径 import 主目录环境键
lazy from ..sdk协议 import 换行JSONRPC传输,远程调用传输错误,远程调用响应错误,远程调用请求超时
lazy from .启动 import 运行时启动,运行时模块名,启动选项工具
lazy from .拆除 import 拆除工具
lazy from .异常 import 传输已关闭错误,请求超时错误,SDK协议错误,SDK拆除错误,SDK启动错误
lazy from .类型 import (
    服务器身份,拆除宽限,提示回执,命令回执,装备通知,
    默认配置档名,默认初始化超时毫秒,默认关闭超时毫秒,默认流结束宽限毫秒,默认终止确认宽限毫秒,
)
if 仅类型检查:
    from .启动 import 运行时启动 as 运行时启动类型

__all__=[
    '标准错误尾上限','子进程线程编号','线路对象工具',
    '通知订阅','Harness客户端',
]

标准错误尾上限=400#够定位一次运行时猝死，又不让长跑进程攒住
子进程线程编号='D2'#读输出与等退出，全库同一套线程分配

class 线路对象工具:
    '判断线协议报文是不是普通字典'

    @staticmethod
    def 是线路对象(待判定值:object)->bool:
        '线协议报文是普通字典，数组与标量都不是'
        return type(待判定值) is dict


class 通知订阅:
    '一条客户端通知流。有存货立刻交出，没有就挂起一个等待者'
    def __init__(自身,过滤:可调用|None,卸订阅:可调用):
        '记下过滤谓词与从客户端表里摘掉自己的闭包'
        自身.队列=双端队列()#已投递、尚未取走的通知
        自身.等待者=双端队列()#按到达顺序排队的等待者
        自身.过滤=过滤#None 表示全部通过
        自身.失败原因=None#终结原因，首次胜出
        自身.锁=互斥锁()
        自身.卸订阅=卸订阅

    def 下一条(自身)->装备通知:
        '阻塞到下一条通知。失败之后已入队的仍可排空，排空后每次调用都抛同一个原因'
        with 自身.锁:
            if len(自身.队列)>0:
                return 自身.队列.popleft()
            失败原因=自身.失败原因
            等待=None
            if 失败原因 is None:#既没有存货也没有失败，挂起一个等待者
                等待=未来()
                自身.等待者.append(等待)
        if 失败原因 is not None:
            raise 失败原因
        return 等待.result()

    def 试取下一条(自身)->装备通知|None:
        '不等待地取走一条已投递的通知；没有则 None'
        with 自身.锁:
            if len(自身.队列)>0:
                return 自身.队列.popleft()
        return None

    def 关闭(自身):
        '丢弃已排队项并放开等待者。这是本订阅自己的结束，不是运行时的失败'
        自身.卸订阅()
        with 自身.锁:
            自身.队列.clear()
        自身.失败于(传输已关闭错误('通知订阅已关闭'))#失败于自己会取锁，不能在上面的 with 里调

    def 失败于(自身,错误:object):
        '首次原因胜出；已入队通知仍可排空。正在等的调用立刻抛出'
        with 自身.锁:
            if 自身.失败原因 is None:
                自身.失败原因=错误
            原因=自身.失败原因
            等待者表=list(自身.等待者)
            自身.等待者.clear()
        for 等待 in 等待者表:
            等待.set_exception(原因)

    def 推入(自身,通知:装备通知):
        '分派一条通知。过滤器由调用方提供，这里必须把它与本订阅隔离，否则一次谓词抛错会打断整条读循环'
        过滤=自身.过滤
        if 过滤 is not None:
            try:
                匹配=过滤(通知)
            except Exception as 错误:#谓词没有可收窄的类型契约，只能整类收下
                自身.卸订阅()
                自身.失败于(错误)
                return
            if not 匹配:
                return
        with 自身.锁:
            等待=自身.等待者.popleft() if len(自身.等待者)>0 else None
            if 等待 is None:
                自身.队列.append(通知)
        if 等待 is not None:
            等待.set_result(通知)

class Harness客户端:
    '经子进程标准输入输出讲 SDK 协议。惰性拉起，关闭即终态'
    def __init__(自身,选项:dict,启动规格:运行时启动|None=None):
        '按启动选项解析一次运行时规格；已解析的规格可直接传入。选项是 dict，字段名沿用上游'
        if 启动规格 is not None:
            自身.规格=启动规格
        else:
            配置=选项
            调用方目录=os.getcwd()
            子进程环境=None
            原始环境=配置['env'] if 'env' in 配置 else None
            if 原始环境 is not None:
                if not isinstance(原始环境,dict):
                    raise SDK启动错误('启动选项 env 必须是字典')
                子进程环境=dict(原始环境)
            环境追加={}
            家目录=配置['dshHome'] if 'dshHome' in 配置 else None
            if 家目录 is not None:
                if not isinstance(家目录,str) or 家目录=='':
                    raise SDK启动错误('启动选项 dshHome 必须是非空字符串')
                环境追加[主目录环境键]=os.path.abspath(os.path.join(调用方目录,家目录))
            工作目录=None
            进程目录=配置['processCwd'] if 'processCwd' in 配置 else None
            if 进程目录 is not None:
                工作目录=os.path.abspath(os.path.join(调用方目录,进程目录))
            配置档=配置['profile'] if 'profile' in 配置 else None
            if 配置档 is None:
                配置档=默认配置档名
            if not isinstance(配置档,str) or 配置档=='':
                raise SDK启动错误('启动选项 profile 必须是非空字符串')
            原始补丁=配置['patches'] if 'patches' in 配置 else None
            补丁列表=[] if 原始补丁 is None else 原始补丁
            if not isinstance(补丁列表,list) or not all(isinstance(补丁项,str) for 补丁项 in 补丁列表):
                raise SDK启动错误('启动选项 patches 必须是字符串列表')
            参数=['-m',运行时模块名,'--profile',配置档]
            for 补丁项 in 补丁列表:
                参数.extend(['--patch',os.path.abspath(os.path.join(调用方目录,补丁项))])
            自身.规格=运行时启动(
                命令=sys.executable,
                参数=tuple(参数),
                工作目录=工作目录,
                环境=子进程环境,
                环境追加=环境追加,
                描述=f'dsh 配置档 {配置档}',
                初始化超时毫秒=启动选项工具.取毫秒(配置,'initializeTimeoutMs',默认初始化超时毫秒),
                请求超时毫秒=启动选项工具.取毫秒(配置,'requestTimeoutMs',None),
                关闭超时毫秒=启动选项工具.取毫秒(配置,'shutdownTimeoutMs',默认关闭超时毫秒),
                流结束宽限毫秒=启动选项工具.取毫秒(配置,'disposeEofGraceMs',默认流结束宽限毫秒),
                终止确认宽限毫秒=启动选项工具.取毫秒(配置,'disposeGraceMs',默认终止确认宽限毫秒),
            )
        自身.子进程=None
        自身.传输=None
        自身.标准错误尾=双端队列(maxlen=标准错误尾上限)#猝死诊断用
        自身.订阅表={}
        自身.会话父表={}#子会话 → 父会话，供会话树过滤
        自身.订阅序号=0
        自身.已退出=False
        自身.退出码=None#未退出时为 None
        自身.拉起错误=None#拉起失败的描述，不含本机路径
        自身.锁=互斥锁()
        自身.关闭门=None#首次关闭的结果门，后来的调用等它

    def 启动(自身):
        '拉起子进程并开始读帧。进程仍活着时幂等；关闭之后拒绝复用'
        with 自身.锁:
            if 自身.关闭门 is not None:
                raise 传输已关闭错误('DeepSeek Harness 运行时客户端已关闭')
            if 自身.子进程 is not None:
                return
            子进程=自身._拉起()
            自身.子进程=子进程
            传输=换行JSONRPC传输(子进程.stdout,子进程.stdin)
            自身.传输=传输#先记下，退出监视一启动就可能用到它
        传输.安装通知处理函数(自身._派发通知)
        传输.启动()
        线程调度器.启动线程(子进程线程编号,自身._读标准错误,'sdk标准错误读取')
        线程调度器.启动线程(子进程线程编号,自身._监视退出,'sdk退出监视')

    def _拉起(自身)->object:
        '按已解析规格建子进程。环境缺席时读父进程环境，解析出的强制项总是盖上去'
        子进程环境=自身.规格.环境
        子进程环境=os.environ.copy() if 子进程环境 is None else dict(子进程环境)
        子进程环境.update(自身.规格.环境追加)
        启动参数={
            'stdin':subprocess.PIPE,
            'stdout':subprocess.PIPE,
            'stderr':subprocess.PIPE,
            'env':子进程环境,
            'bufsize':0,#按帧自己切行，不要再叠一层缓冲
        }
        if 自身.规格.工作目录 is not None:
            启动参数['cwd']=自身.规格.工作目录
        try:
            return subprocess.Popen([自身.规格.命令,*自身.规格.参数],**启动参数)
        except OSError as 错误:
            自身.拉起错误=f'{type(错误).__name__}: {错误.strerror}'
            raise 自身._关闭错误('运行时进程拉起失败') from 错误

    def _读标准错误(自身):
        '把标准错误按行收进有界尾部。运行时往 stderr 写什么是它的自由，这里绝不因此中断协议'
        子进程=自身.子进程
        未成行字节=b''
        while True:
            数据块=子进程.stderr.read(4096)
            if not 数据块:
                break
            未成行字节+=数据块
            行列表=未成行字节.split(b'\n')
            未成行字节=行列表.pop()#最后一段可能还没写完
            for 每行 in 行列表:
                自身._收标准错误行(每行)
        自身._收标准错误行(未成行字节)

    def _收标准错误行(自身,原始行:bytes):
        '空行不进尾部'
        文本=原始行.decode('utf-8',errors='replace').strip()
        if 文本!='':
            自身.标准错误尾.append(文本)

    def _监视退出(自身):
        '记下退出码，让传输与全部订阅立刻失败。阻塞在 wait 上，退出即结束'
        子进程=自身.子进程
        退出码=子进程.wait()
        with 自身.锁:
            自身.退出码=退出码
            自身.已退出=True
            传输=自身.传输
        if 传输 is not None:
            传输.关闭()
        自身._令订阅失败(自身._关闭错误('DeepSeek Harness 运行时已退出'))

    def 初始化(自身,参数:dict)->服务器身份:
        '做一次进程级握手并交出线稳定身份。缺身份即协议破坏'
        结果=自身.发送请求('initialize',dict(参数),自身.规格.初始化超时毫秒)
        信息=结果['serverInfo'] if 线路对象工具.是线路对象(结果) and 'serverInfo' in 结果 else None
        if (not 线路对象工具.是线路对象(信息)
            or 'name' not in 信息 or 'version' not in 信息
            or not isinstance(信息['name'],str) or not isinstance(信息['version'],str)):
            raise SDK协议错误(f'initialize 未返回服务器身份：{结果}')
        return 服务器身份(信息['name'],信息['version'])

    def 排队提示(自身,会话号:str,内容块列表:list,时区:str|None=None)->str:
        '把一条用户消息排进持久收件箱。返回的是准入回执，不是回合结果'
        请求参数={'sessionId':会话号,'contentBlocks':内容块列表}
        if 时区 is not None:
            请求参数['timeZone']=时区
        结果=自身.发送请求('session/prompt',请求参数)
        消息标识=结果['messageId'] if 线路对象工具.是线路对象(结果) and 'messageId' in 结果 else None
        if not isinstance(消息标识,str):
            raise SDK协议错误(f'session/prompt 未返回消息 id：{结果}')
        return 消息标识

    def 恢复会话(自身,会话号:str,权限模式:object=None):
        '恢复已持久化历史，不排任何提示。缺会话或已被占用由运行时拒绝'
        请求参数={'sessionId':会话号}
        if 权限模式 is not None:
            请求参数['permissionMode']=权限模式
        自身.发送请求('session/resume',请求参数)

    def 取工作目录(自身,会话号:str)->str:
        '读一个会话的有效工作目录，缺失时由运行时恢复'
        return 自身._工作目录请求('session/working-directory/get',{'sessionId':会话号})

    def 设工作目录(自身,会话号:str,路径:str)->str:
        '换一个会话的有效工作目录，不改变它的来处'
        return 自身._工作目录请求('session/working-directory/set',{'sessionId':会话号,'path':路径})

    def _工作目录请求(自身,方法:str,请求参数:dict)->str:
        '两个工作目录方法共用的回包校验'
        结果=自身.发送请求(方法,请求参数)
        工作目录=结果['cwd'] if 线路对象工具.是线路对象(结果) and 'cwd' in 结果 else None
        if not isinstance(工作目录,str):
            raise SDK协议错误(f'{方法} 未返回工作目录：{结果}')
        return 工作目录

    def 发送请求(自身,方法:str,参数:object=None,超时毫秒:int|float|None=None)->object:
        '发送一条 JSON-RPC 请求并阻塞到结果。对端错误原样抛，超时与传输失败各有本包异常'
        自身.启动()
        with 自身.锁:
            已退出=自身.已退出
            拉起错误=自身.拉起错误
            传输=自身.传输
        if 已退出 or 拉起错误 is not None:
            raise 自身._关闭错误('DeepSeek Harness 运行时未在运行')
        if 传输 is None:
            raise 传输已关闭错误('DeepSeek Harness 运行时未在运行')
        超时=超时毫秒 if 超时毫秒 is not None else 自身.规格.请求超时毫秒
        return 自身._在传输上请求(传输,方法,参数 if 参数 is not None else {},超时)

    def _在传输上请求(自身,传输:换行JSONRPC传输,方法:str,载荷:object,超时毫秒:int|float|None)->object:
        '把传输层异常翻成本包面。关闭路径也走这里，那时不再经过启动检查'
        try:
            if 超时毫秒 is None:
                return 传输.发送请求(方法,载荷)
            return 传输.发送请求(方法,载荷,超时毫秒/1000.0)
        except 远程调用请求超时 as 错误:
            raise 请求超时错误(f'{方法} 等待 {自身.规格.描述} 超时，已过 {round(超时毫秒)}ms') from 错误
        except 远程调用响应错误:
            raise
        except 远程调用传输错误 as 错误:
            raise 自身._关闭错误(str(错误)) from 错误

    def 订阅通知(自身,过滤:可调用|None=None)->通知订阅:
        '订阅服务端通知。客户端已关闭或进程已死时，返回的订阅生来就是失败的'
        with 自身.锁:
            订阅标识=自身.订阅序号
            自身.订阅序号=订阅标识+1
            订阅=通知订阅(过滤,自身._摘订阅闭包(订阅标识))
            已终结=自身.关闭门 is not None or 自身.已退出 or 自身.拉起错误 is not None
            if not 已终结:
                自身.订阅表[订阅标识]=订阅
        if 已终结:
            订阅.失败于(自身._关闭错误('DeepSeek Harness 运行时已关闭'))#在客户端锁外做，避免与卸订阅互等
        return 订阅

    def _摘订阅闭包(自身,订阅标识:int)->可调用:
        '订阅关闭时把登记表里的这一条摘掉'
        def 摘订阅():
            '按构造时记下的标识摘登记'
            with 自身.锁:
                自身.订阅表.pop(订阅标识,None)
        return 摘订阅

    def 订阅会话树(自身,会话号:str)->通知订阅:
        '订阅本会话及其后代。系谱只来自 subagent.started'
        def 树内(通知:装备通知)->bool:
            '本会话或其后代发出的通知'
            方法=通知.方法
            原始参数=通知.参数
            请求参数=原始参数 if 线路对象工具.是线路对象(原始参数) else {}
            if 方法=='subagent.started' or 方法=='subagent.finished':
                父会话号=请求参数['parentSessionId'] if 'parentSessionId' in 请求参数 else None
                子会话号=请求参数['childSessionId'] if 'childSessionId' in 请求参数 else None
                if isinstance(父会话号,str) and 自身._是后代(父会话号,会话号):
                    return True
                return 子会话号==会话号
            相关会话号=请求参数['sessionId'] if 'sessionId' in 请求参数 else None
            return isinstance(相关会话号,str) and 自身._是后代(相关会话号,会话号)
        return 自身.订阅通知(树内)

    def _派发通知(自身,方法:str,参数:object):
        '先记下系谱边，再让每个订阅按自己的过滤器决定收不收'
        通知=装备通知(方法,参数)
        自身._记录会话关系(通知)
        with 自身.锁:
            订阅列表=list(自身.订阅表.values())
        for 订阅 in 订阅列表:
            订阅.推入(通知)

    def _记录会话关系(自身,通知:装备通知):
        '只有 subagent.started 提供父子边'
        if 通知.方法!='subagent.started':
            return
        请求参数=通知.参数
        父会话号=请求参数['parentSessionId'] if 'parentSessionId' in 请求参数 else None
        子会话号=请求参数['childSessionId'] if 'childSessionId' in 请求参数 else None
        是有效边=isinstance(父会话号,str) and 父会话号!='' and isinstance(子会话号,str) and 子会话号!='' and 父会话号!=子会话号
        if 是有效边:
            with 自身.锁:
                自身.会话父表[子会话号]=父会话号

    def _是后代(自身,会话号:str,根会话号:str)->bool:
        '沿父链上走。父表只向上延伸，遇到重复点说明对端给了畸形边，就此停下'
        with 自身.锁:
            已走过=set()
            当前会话号=会话号
            while 当前会话号 not in 已走过:
                if 当前会话号==根会话号:
                    return True
                已走过.add(当前会话号)
                父会话号=自身.会话父表[当前会话号] if 当前会话号 in 自身.会话父表 else None
                if 父会话号 is None:
                    return False
                当前会话号=父会话号
        return False

    def _令订阅失败(自身,错误:object):
        '给全部活动订阅同一个终结原因'
        with 自身.锁:
            订阅列表=list(自身.订阅表.values())
        for 订阅 in 订阅列表:
            订阅.失败于(错误)

    def 关闭(自身):
        '先协议 shutdown，再走拆除阶梯。幂等，阻塞到完整拆除，失败原样抛出'
        with 自身.锁:
            已有结果门=自身.关闭门
            if 已有结果门 is None:
                结果门=未来()
                自身.关闭门=结果门
            else:
                结果门=None
        if 结果门 is None:
            已有结果门.result()
            return
        try:
            自身._执行关闭()
        except (SDK拆除错误,传输已关闭错误,请求超时错误,远程调用响应错误) as 错误:
            结果门.set_exception(错误)
            raise
        结果门.set_result(None)

    def _执行关闭(自身):
        'shutdown 无论成败都接着走拆除阶梯：运行时可能已经卡死，阶梯才是权威收尾'
        with 自身.锁:
            子进程=自身.子进程
            传输=自身.传输
        if 子进程 is None:
            return None
        if 传输 is not None:
            try:
                自身._在传输上请求(传输,'shutdown',{},自身.规格.关闭超时毫秒)
            except (请求超时错误,传输已关闭错误,远程调用响应错误) as 错误:
                自身.标准错误尾.append(f'shutdown 请求失败：{错误}')
        宽限=拆除宽限(自身.规格.流结束宽限毫秒,自身.规格.终止确认宽限毫秒)
        平台名=sys.platform
        if 子进程.poll() is None:
            已关输入=False
            if 子进程.stdin is not None:
                try:
                    子进程.stdin.close()
                except OSError:
                    已关输入=True
            if not 已关输入:
                if not 拆除工具.是否限内退出(子进程,宽限.流结束宽限毫秒):
                    if 平台名!='win32':
                        子进程.terminate()
                        if not 拆除工具.是否限内退出(子进程,宽限.终止确认宽限毫秒):
                            子进程.kill()
                            if not 拆除工具.是否限内退出(子进程,宽限.终止确认宽限毫秒):
                                raise SDK拆除错误(f'运行时进程在强制结束后的 {宽限.终止确认宽限毫秒}ms 内没有退出')
                    else:
                        子进程.kill()
                        if not 拆除工具.是否限内退出(子进程,宽限.终止确认宽限毫秒):
                            raise SDK拆除错误(f'运行时进程在强制结束后的 {宽限.终止确认宽限毫秒}ms 内没有退出')
        if 传输 is not None:
            传输.关闭()
        自身._令订阅失败(自身._关闭错误('DeepSeek Harness 运行时客户端已关闭'))
        return None

    def _关闭错误(自身,原因:str)->传输已关闭错误:
        '把原因、退出码与标准错误尾部拼成一条诊断。不含任何本机路径'
        段列表=[f'{自身.规格.描述}: {原因}']
        if 自身.拉起错误 is not None:
            段列表.append(f'拉起错误：{自身.拉起错误}')
        if 自身.退出码 is not None:
            段列表.append(f'退出码：{自身.退出码}')
        if len(自身.标准错误尾)>0:
            段列表.append('标准错误尾部：\n'+'\n'.join(自身.标准错误尾))
        return 传输已关闭错误('\n'.join(段列表))

