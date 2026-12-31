'一路 PTY、有界屏幕和可拆开的浏览器跟随者'
from __future__ import annotations
lazy import codecs
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy import threading
lazy from threading import Event as 事件
lazy from threading import Condition as 条件变量
lazy from threading import RLock as 可重入锁
lazy from collections import deque
lazy from ...基础设施.通用工具 import utf8字节数,重载运算符,是否整值数
lazy from .异常 import 终端控制拒绝,终端控制器错误工具
lazy from .输出跟随 import 终端跟随
lazy from .保持 import 终端保持,终端时钟工具
if 仅类型检查:
    from ...子进程.子进程 import 句柄

__all__=['浏览器终端']

制表宽=8#制表停
控制序列=re.compile(r'\x1b\[([\x30-\x3f]*)[\x20-\x2f]*([\x40-\x7e])')#CSI
默认样式=()#无 SGR


class 终端屏幕:
    '有界行缓冲。支持回车、换行、退格、制表、擦行擦屏与 SGR；全屏光标定位不支持'
    def __init__(自身,列数:int,行数:int,回滚行:int):
        '从一行空屏开始，回滚行也计入总行数上限'
        自身.列数=列数
        自身.行数=行数#可见行
        自身.回滚行=回滚行
        自身.行列表=[[]]#格是(字,SGR)
        自身.光标列=0
        自身.样式=默认样式
        自身._待处理=''#跨块的不完整转义

    @重载运算符('<<')
    def 写入(自身,文本:str):
        '按控制序列推进行缓冲。SGR 原样留在行文本里，由界面重放'
        缓冲=自身._待处理+文本#接上上次未完的转义
        自身._待处理=''
        位置=0
        while 位置<len(缓冲):
            字=缓冲[位置]
            if 字=='\x1b':
                下一位置=自身._转义(缓冲,位置)
                if 下一位置 is None:
                    自身._待处理=缓冲[位置:]#留到下一块
                    return
                位置=下一位置
                continue
            #回车换行退格制表推进光标。BEL、DEL 与其余 C0 不占位
            if 字=='\r':
                自身.光标列=0
            elif 字=='\n':
                自身._新行()
            elif 字=='\b':
                自身.光标列=max(0,自身.光标列-1)
            elif 字=='\t':
                自身._制表()
            elif 字=='\x07' or 字=='\x7f' or 字<' ':
                pass
            else:
                自身._写字符(字)
            位置+=1

    def 改尺寸(自身,列数:int,行数:int):
        '只改尺寸并裁掉超出的历史行，不重排已有行'
        自身.列数=列数
        自身.行数=行数
        自身.光标列=min(自身.光标列,列数)
        自身._裁剪()

    def 取快照(自身)->dict:
        '纯数据屏幕。行文本保留 SGR，界面按行解析'
        return {
            'lines':[自身._行文本(行) for 行 in 自身.行列表],
            'cols':自身.列数,
            'rows':自身.行数,
            'scrollback':自身.回滚行,
        }

    def _转义(自身,缓冲:str,位置:int)->int|None:
        '解析一个转义序列。没收全返回 None，否则返回新下标'
        if 位置+1>=len(缓冲):
            return None
        次=缓冲[位置+1]
        if 次=='[':#CSI
            匹配=控制序列.match(缓冲,位置)
            if 匹配 is None:
                return None
            自身._处理CSI(匹配.group(1) or '',匹配.group(2) or '')
            return 匹配.end()
        if 次==']':#OSC
            终止=自身._找OSC结束(缓冲,位置+2)
            if 终止 is None:
                return None
            return 终止
        return 位置+2#其余两字符转义丢掉

    def _找OSC结束(自身,缓冲:str,起点:int)->int|None:
        'BEL 或 ST 结束，未找到返回 None'
        索引=起点
        while 索引<len(缓冲):
            if 缓冲[索引]=='\x07':#BEL
                return 索引+1
            if 缓冲[索引]=='\x1b' and 索引+1<len(缓冲) and 缓冲[索引+1]=='\\':#ST
                return 索引+2
            索引+=1
        return None

    def _处理CSI(自身,参数:str,终字:str):
        '只处理 SGR、擦行与擦屏，其余光标定位类序列丢弃'
        if 终字=='m':#SGR
            自身._折样式(参数)
            return
        if 终字=='K':#擦行
            模式=参数.split(';')[0] if 参数!='' else ''
            行=自身.行列表[-1]
            if 模式=='2':#整行
                自身.行列表[-1]=[]
            elif 模式=='1':#行首到光标
                for 索引 in range(0,min(自身.光标列+1,len(行))):
                    行[索引]=(' ',默认样式)
            else:#光标到行尾
                del 行[自身.光标列:]
            return
        if 终字=='J':#擦屏
            模式=参数.split(';')[0] if 参数!='' else ''
            if 模式=='2' or 模式=='3':#整屏
                自身.行列表=[[]]
                自身.光标列=0
            elif 模式=='1':#屏首到光标
                for 行 in 自身.行列表[:-1]:
                    行.clear()
                行=自身.行列表[-1]
                for 索引 in range(0,min(自身.光标列+1,len(行))):
                    行[索引]=(' ',默认样式)
            else:#光标到屏尾
                del 自身.行列表[-1][自身.光标列:]
            return

    def _折样式(自身,参数:str):
        '空参数与 0 复位；其余序列原样累积给后续字符'
        码列表=参数.split(';') if 参数!='' else ['0']
        if '0' in 码列表:
            自身.样式=默认样式
        其余=[码 for 码 in 码列表 if 码!='' and 码!='0']#复位后仍生效的码
        if len(其余)>0:
            序列='\x1b['+';'.join(其余)+'m'
            自身.样式=自身.样式+(序列,)

    def _写字符(自身,字:str):
        '写到当前列并按列宽延迟换行'
        if 自身.光标列>=自身.列数:
            自身._新行()
        行=自身.行列表[-1]
        while len(行)<自身.光标列:
            行.append((' ',默认样式))
        if len(行)==自身.光标列:
            行.append((字,自身.样式))
        else:
            行[自身.光标列]=(字,自身.样式)
        自身.光标列+=1

    def _制表(自身):
        '走到下一个制表停，补空格'
        停=(自身.光标列//制表宽+1)*制表宽#下一个停
        停=min(停,自身.列数)#不越界
        行=自身.行列表[-1]
        while 自身.光标列<停:
            while len(行)<自身.光标列:
                行.append((' ',默认样式))
            if len(行)==自身.光标列:
                行.append((' ',自身.样式))
            自身.光标列+=1

    def _新行(自身):
        '另起一行并裁掉超出的历史'
        自身.行列表.append([])
        自身.光标列=0
        自身._裁剪()

    def _裁剪(自身):
        '总行数不超过可见行加回滚行，至少留一行'
        上限=自身.行数+自身.回滚行
        if 上限<1:
            上限=1
        超出=len(自身.行列表)-上限
        if 超出>0:
            del 自身.行列表[:超出]

    def _行文本(自身,行:list)->str:
        '把格子序列化回带 SGR 的文本'
        片段=[]
        当前=默认样式
        for 字,样式 in 行:
            if 样式!=当前:
                if len(当前)>0:#先复位
                    片段.append('\x1b[0m')
                片段.extend(样式)
                当前=样式
            片段.append(字)
        if len(当前)>0:#行尾复位
            片段.append('\x1b[0m')
        return ''.join(片段)


class 浏览器终端:
    '进程寿命独立于跟随者和组件寿命'
    def __init__(自身,句柄:句柄,信息:dict,回滚行:int,最大缓冲字节:int):
        '装上屏幕并开始排空进程输出'
        自身.句柄=句柄
        自身.info=信息
        自身._最大缓冲字节=最大缓冲字节
        自身.屏幕=终端屏幕(信息['cols'],信息['rows'],回滚行)
        自身.跟随者=set()#还在收输出的附着
        自身.序号=0
        自身._操作锁=可重入锁()#屏幕、输入和快照串行
        自身._已退出=False#提供方完成先于排空
        自身._关闭任务=None#进行中的进程清理
        自身._保持器=None#提交后才有
        自身._控制=None#当前独占输入的跟随者
        自身._排空=事件()#输出消费结束
        threading.Thread(target=自身._消费输出,daemon=True).start()

    def 监视(自身,策略:dict,关闭中:可调用,已关:可调用,失败时:可调用):
        '分配提交给会话所有者之后才开始监视'
        def 终止():
            '先关上身份，再等进程自己结束，然后摘掉所有者记录'
            关闭中()
            自身._关闭进程()
            已关()

        自身._保持器=终端保持(策略,自身.句柄.检查活动,终止,失败时)

    def 保持进程(自身):
        '独立于输出附着保持已提交的进程'
        if 自身._保持器 is None:
            raise RuntimeError('终端尚未提交')
        yield from 自身._保持器.保持()

    def 附着(自身,输入:object,限额:dict,信号:object,输入窗口:object=None):
        '独占输入。更早的附着继续收输出。先给屏幕，再给输出、状态和确认'
        跟随者=终端跟随(自身._最大缓冲字节)

        def 建立基线()->dict:
            '在操作锁里登记控制者并做出屏幕快照'
            自身._控制=跟随者
            自身._广播状态()
            快照={'type':'snapshot','sequence':自身.序号,'screen':自身.屏幕.取快照(),'info':自身.info,'writable':自身._可写(跟随者)}
            if 输入窗口 is not None:#载体有入站帧上限
                快照['inputWindow']=输入窗口
            自身.跟随者.add(跟随者)
            return 快照

        基线=自身._排入(建立基线)
        输入迭代=iter(输入)
        命令线程=threading.Thread(target=自身._消费输入,args=(输入迭代,跟随者,限额,信号),daemon=True)#边输出边读命令
        命令线程.start()
        try:
            yield 基线
            yield from 跟随者.读取()
        finally:#只拆这一路
            自身.跟随者.discard(跟随者)
            跟随者.关闭()
            if 自身._控制 is 跟随者:
                自身._控制=None
                自身._广播状态()
            关闭迭代=getattr(输入迭代,'close',None)#同步迭代器的 return
            if 关闭迭代 is not None:
                关闭迭代()#打断next
            命令线程.join()

    def 重命名(自身,标题:str):
        '把显示名发给每一个已附着的视图'
        自身.info={**自身.info,'title':标题}
        自身._广播状态()

    def 关闭(自身):
        '等进程自己结束，再放开屏幕。失败可以再试'
        if 自身._保持器 is not None:
            自身._保持器.关闭()#由保持去终止
            return
        自身._关闭进程()#没有监视时直接关进程

    def 释放(自身):
        '停止无人值守调度并等最后一次进程清理'
        if 自身._保持器 is not None:
            自身._保持器.释放()
            return
        自身._关闭进程()#没有监视时直接关进程

    def _消费输入(自身,输入迭代:object,跟随者:终端跟随,限额:dict,信号:object):
        '按序号吃命令。序列缺口让这一路失败，控制拒绝只确认不重放'
        序号=0
        #序号从 1 连续。缺口让这一路失败，不杀掉终端
        try:
            while True:
                try:
                    命令=next(输入迭代)
                except StopIteration:
                    跟随者.关闭()
                    return
                if not 跟随者.仍活动:
                    return
                序号+=1
                if not 是否整值数(命令['sequence']) or 命令['sequence']!=序号:
                    raise RuntimeError('终端输入序列有缺口')

                def 执行(命令:dict=命令):
                    '在屏幕锁里写或改尺寸'
                    自身._要求控制(跟随者)
                    #write 超字节或 resize 超尺寸则拒绝
                    if 命令['type']=='write':
                        if utf8字节数(命令['data'])>限额['maxInputBytes']:
                            raise RuntimeError('终端输入超过配置上限')
                        if 自身._保持器 is not None:
                            自身._保持器.作废()#输入打断空闲
                        终端时钟工具.等到结果(自身.句柄.写入(命令['data']))
                    elif 命令['type']=='resize':
                        列数=命令['cols']
                        行数=命令['rows']
                        if (isinstance(列数,bool) or not isinstance(列数,int) or 列数<2 or 列数>限额['maxCols']
                                or isinstance(行数,bool) or not isinstance(行数,int) or 行数<1 or 行数>限额['maxRows']):
                            raise RuntimeError('终端尺寸超过配置上限')
                        终端时钟工具.等到结果(自身.句柄.调整尺寸(列数,行数))
                        自身.屏幕.改尺寸(列数,行数)
                        自身.info={**自身.info,'cols':列数,'rows':行数}
                        自身._广播状态()
                    else:
                        raise RuntimeError('终端输入命令不是已知类型')

                #控制拒绝只确认不重放。其余失败拆掉这一路
                try:
                    自身._排入(执行)
                    跟随者 << {'type':'ack','sequence':序号}
                except BaseException as 错误:
                    拒绝=终端控制器错误工具.取终端控制器错误(错误)
                    if isinstance(拒绝,终端控制拒绝):
                        跟随者 << {'type':'ack','sequence':序号,'refusal':拒绝.原因}
                    elif 自身._已退出:
                        跟随者 << {'type':'ack','sequence':序号,'refusal':'not-running'}
                    else:
                        raise
        except BaseException as 错误:
            if isinstance(错误,Exception):
                跟随者.失败(错误)
            else:
                跟随者.失败(RuntimeError(str(错误)))#收成Error

    def _可写(自身,跟随者:终端跟随)->bool:
        '只有当前控制者、进程仍在跑、且还没开始关闭时可写'
        未退出=not 自身._已退出
        未关=自身._关闭任务 is None
        在跑=自身.info['state']=='running'
        是控制=自身._控制 is 跟随者
        return 未退出 and 未关 and 在跑 and 是控制

    def _广播状态(自身):
        '给每一路推一条状态帧'
        for 跟随者 in list(自身.跟随者):#推入时可能摘掉
            跟随者 << {'type':'state','info':自身.info,'writable':自身._可写(跟随者)}

    def _要求控制(自身,跟随者:终端跟随):
        '未运行或输入在另一路时拒绝，不拆掉输出附着'
        if 自身._已退出 or 自身._关闭任务 is not None or 自身.info['state']!='running':
            raise 终端控制拒绝('终端未在运行','not-running')
        if 自身._控制 is not 跟随者 or not 跟随者.仍活动:
            raise 终端控制拒绝('终端输入由另一个附件控制','read-only')

    def _广播(自身,帧:dict):
        '把一帧推进每一路跟随者'
        for 跟随者 in list(自身.跟随者):#推入时可能摘掉
            跟随者 << 帧

    def _排入(自身,操作:可调用)->object:
        '串行执行。这一次的失败由调用方收下，后面的清理仍能跑'
        with 自身._操作锁:
            return 操作()

    def _关闭进程(自身):
        '等进程自己结束并排空输出。失败则清掉任务，允许再试'
        进行中的关闭=自身._关闭任务
        if 进行中的关闭 is not None:
            进行中的关闭.wait()
            if 进行中的关闭.错误 is not None:
                raise 进行中的关闭.错误
            return
        完成=事件()
        完成.错误=None#失败写在这一次上
        自身._关闭任务=完成#可写立刻变成假
        try:
            自身.句柄.完成.wait()
            自身._排空.wait()
            for 跟随者 in list(自身.跟随者):
                跟随者.完结()
            自身.跟随者.clear()
        except BaseException as 错误:
            完成.错误=错误
            自身._关闭任务=None
            完成.set()
            raise
        完成.set()

    def _消费输出(自身):
        '按投递顺序解码。进程结束后再发布退出或失败'
        解码器=codecs.getincrementaldecoder('utf-8-sig')('replace')#忽略BOM，坏字节替换
        队列=deque()
        条件=条件变量()
        结束了={'值':False}
        结局={'完成':事件(),'值':None,'错误':None,'好':False}

        def 成功(退出值:object=None):
            '提供方完成。退出标志先于排空和发布'
            自身._已退出=True
            结局['值']=退出值
            结局['好']=True
            结局['完成'].set()

        def 失败结局(错误:object=None):
            'done 拒绝。先排空再走失败'
            结局['错误']=错误
            结局['完成'].set()

        def 等退出():
            '子进程退出后记下结局。done 是退出事件'
            自身.句柄.完成.wait()
            成功(自身.句柄.退出事实[0])
        threading.Thread(target=等退出,daemon=True).start()#不等排空就等退出

        def 在数据(输出块:object):
            '收下一块输出'
            if isinstance(输出块,str):
                输出块=输出块.encode('utf-8')#按字节解码
            with 条件:
                队列.append(输出块)
                条件.notify()

        def 在结束(*位置参数:object):
            '用户可见输出结束'
            with 条件:
                结束了['值']=True
                条件.notify()

        自身.句柄.输出.监听('data',在数据)
        自身.句柄.输出.一次('end',在结束)#排空已排队输出后结束
        #解码到 end，刷出尾部后再等退出事实
        try:
            while True:
                with 条件:
                    while len(队列)==0 and not 结束了['值']:
                        条件.wait()
                    if len(队列)==0 and 结束了['值']:
                        break
                    输出块=队列.popleft()
                自身._写出屏幕(解码器.decode(输出块))
            自身._写出屏幕(解码器.decode(b'',True))#刷出尾部
            结局['完成'].wait()
            if not 结局['好']:
                if isinstance(结局['错误'],BaseException):
                    raise 结局['错误']
                raise RuntimeError(str(结局['错误']))
            自身.info={**自身.info,'state':'exited','exitCode':结局['值'].退出码}
        except BaseException as 错误:
            自身.info={**自身.info,'state':'failed','error':str(错误)}
        自身._广播状态()
        自身._排空.set()#关闭进程可以继续

    def _写出屏幕(自身,数据:str):
        '空串跳过。屏幕与广播在同一把锁里推进'
        if len(数据)==0:
            return

        def 写入():
            '写入屏幕并广播这一段输出'
            自身.屏幕 << 数据
            自身.序号+=1
            自身._广播({'type':'output','sequence':自身.序号,'data':数据})

        自身._排入(写入)
