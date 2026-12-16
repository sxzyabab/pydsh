'叠在子进程终端原语上的持久 PTY 会话。有界文本缓冲用首块和尾块串起保留文本，发送操作是一次还没结算的写入'
import codecs,threading
from dataclasses import dataclass as 数据类
from ...工具.线程调度 import 排期
from ...基础设施.通用工具 import 当前毫秒
from ...基础设施.通用工具 import 保留utf8尾部字节
from ..终端 import 终端错误
from .异常 import 终端bash错误
from .清洗 import 受控提示符,终端清洗器

@数据类(frozen=True)
class 文本快照:
    '缓冲里当前可见文本。已截断表示曾经丢掉过前缀'
    文本:str
    已截断:bool

@数据类(frozen=True)
class 终端状态:
    'bash 会话是在跑还是已退出。running 不带退出码和信号'
    种类:str
    退出码:object=None
    信号:object=None

    def 成字典(自身):
        '交给别的包时按原键。running 不带退出字段'
        if 自身.种类=='running':
            return {'kind':'running'}
        return {'kind':自身.种类,'exitCode':自身.退出码,'signal':自身.信号}

工作线程=threading.Thread

def 安排定时(回调,毫秒):
    '安排一次延迟回调，返回取消函数'
    延迟毫秒=毫秒 if 毫秒>0 else 1#排期不接受非正延迟，原 0 秒表示尽快
    return 排期(延迟毫秒,回调)

def 清除定时器(这次定时器):
    '取消尚未触发的定时器。活动定时器是 [取消函数]，截止定时器保持为空'
    if 这次定时器 is None:
        return
    取消=这次定时器[0]
    if 取消 is not None:
        取消()

合并块单元=4096

def 码元表(文本):
    '把 Unicode 文本拆成 UTF-16 码元列表'
    码元列表=[]
    for 字符 in 文本:
        码点=ord(字符)
        if 码点>0xFFFF:
            码点=码点-0x10000
            码元列表.append(0xD800+(码点>>10))
            码元列表.append(0xDC00+(码点&0x3FF))
        else:
            码元列表.append(码点)
    return 码元列表

def 码元串(文本):
    '按 UTF-16 码元拷贝，保留孤立代理'
    return ''.join(chr(单元) for 单元 in 码元表(文本))

def 从码元串(文本):
    '把 UTF-16 码元串还原成 Python 文本'
    码点列表=[]
    下标=0
    while 下标<len(文本):
        码点=ord(文本[下标])
        if 0xD800<=码点<=0xDBFF and 下标+1<len(文本):
            低位码元=ord(文本[下标+1])
            if 0xDC00<=低位码元<=0xDFFF:
                码点列表.append(chr(0x10000+((码点-0xD800)<<10)+(低位码元-0xDC00)))
                下标+=2
                continue
        码点列表.append(文本[下标])
        下标+=1
    return ''.join(码点列表)

def utf16的utf8字节(单元串):
    '按 UTF-16 码元串计 UTF-8 字节数（与线协议字节预算一致）'
    总=0
    下标=0
    while 下标<len(单元串):
        码点=ord(单元串[下标])
        if 0xD800<=码点<=0xDBFF and 下标+1<len(单元串):
            低位码元=ord(单元串[下标+1])
            if 0xDC00<=低位码元<=0xDFFF:
                总+=4
                下标+=2
                continue
        if 码点<0x80:
            总+=1
        elif 码点<0x800:
            总+=2
        else:#三字节，含孤立代理
            总+=3
        下标+=1
    return 总

class 文本块:
    '一块有界缓冲分片'
    def __init__(自身,文本,起点=0,下一个=None):
        '记下文本、起点与后继'
        自身.文本=文本
        自身.起点=起点
        自身.下一个=下一个

class 有界文本缓冲:
    '按字节与可选行数上限保留尾部文本；追加均摊，读取拼回保留块'
    def __init__(自身,最大字节,最大行数=None):
        '字节与可选行数上限'
        自身.首块=None
        自身.尾块=None
        自身.字节=0
        自身.换行=0
        自身.末码元=0
        自身.已丢=False
        自身.最大字节=最大字节
        自身.最大行数=最大行数

    @property
    def 已截断(自身):
        '是否因上限丢过前缀'
        return 自身.已丢

    @property
    def 为空(自身):
        '是否没有任何保留文本'
        return 自身.首块 is None

    def 追加(自身,文本):
        '追加文本并按上限截断'
        if len(文本)==0:
            return
        文本=码元串(文本)#UTF-16 拷贝，不替换孤立代理
        自身.字节+=utf16的utf8字节(文本)
        尾块=自身.尾块
        if 尾块 is not None:#可能跨块合成代理对
            上一码元=自身.末码元
            本块首码元=ord(文本[0])
            if 0xD800<=上一码元<=0xDBFF and 0xDC00<=本块首码元<=0xDFFF:
                自身.字节-=2#两段三字节合成四字节
        下标=文本.find('\n')
        while 下标!=-1:
            自身.换行+=1
            下标=文本.find('\n',下标+1)
        自身.末码元=ord(文本[len(文本)-1])
        if 尾块 is not None and 尾块 is not 自身.首块 and len(尾块.文本)+len(文本)<=合并块单元:
            尾块.文本+=文本
        else:
            if 尾块 is not None and len(尾块.文本)<=合并块单元:
                尾块.文本=码元串(尾块.文本)#脱离原存储
            新块=文本块(文本)
            if 尾块 is None:
                自身.首块=新块
            else:
                尾块.下一个=新块
            自身.尾块=新块
        #超限时从首块逐码元丢掉；代理对一次走两码元
        while 自身.首块 is not None and (自身.字节>自身.最大字节 or (自身.最大行数 is not None and 自身.换行>=自身.最大行数)):
            首块=自身.首块
            第一=ord(首块.文本[首块.起点])
            if 首块.起点+1<len(首块.文本):
                第二=ord(首块.文本[首块.起点+1])
            elif 首块.下一个 is not None and len(首块.下一个.文本)>0:
                第二=ord(首块.下一个.文本[0])
            else:
                第二=None
            成对=0xD800<=第一<=0xDBFF and 第二 is not None and 0xDC00<=第二<=0xDFFF
            if 成对:
                自身.字节-=4
            elif 第一<0x80:
                自身.字节-=1
            elif 第一<0x800:
                自身.字节-=2
            else:
                自身.字节-=3
            if 第一==10:
                自身.换行-=1
            自身.前进(2 if 成对 else 1)
            自身.已丢=True
        首块=自身.首块
        if 首块 is not None and 首块.起点>=len(首块.文本)/2:#丢掉至少一半后再拷贝
            首块.文本=码元串(首块.文本[首块.起点:])
            首块.起点=0

    def 前进(自身,单元数):
        '从首块丢掉若干 UTF-16 码元'
        while 单元数>0 and 自身.首块 is not None:
            首块=自身.首块
            可走=min(单元数,len(首块.文本)-首块.起点)
            首块.起点+=可走
            单元数-=可走
            if 首块.起点==len(首块.文本):
                自身.首块=首块.下一个
        if 自身.首块 is None:
            自身.尾块=None

    def 消费(自身):
        '取出并清空增量'
        读出=自身.快照()
        自身.首块=None
        自身.尾块=None
        自身.字节=0
        自身.换行=0
        自身.已丢=False
        return {'delta':读出.文本,'truncated':读出.已截断}#读取输出要离开本包

    def 快照(自身):
        '只看不清空'
        块列表=[]
        分片=自身.首块
        while 分片 is not None:
            块列表.append(分片.文本[分片.起点:])
            分片=分片.下一个
        return 文本快照(从码元串(''.join(块列表)),自身.已丢)

class 本地发送操作:
    '后端拥有的活动发送；每个 PTY 会话恰好可以有一个活动发送'
    def __init__(自身,最大字节,开始时刻):
        '字节上限与起始时刻'
        自身.输出=有界文本缓冲(最大字节)
        自身.完成事件=threading.Event()
        自身.结果值=None
        自身.失败值=None
        自身.已结算=False
        自身.初始前台已离开等待=True#默认当作已离开等待
        自身.初始前台进程组=None
        自身.开始时刻=开始时刻

    @property
    def done(自身):
        '就绪、超时或顶层进程退出后决议'
        return 自身.完成事件#等到后读结果值或失败值

    def 追加(自身,文本):
        '未结算才收输出'
        if not 自身.已结算:
            自身.输出.追加(文本)

    def 结算(自身,等待原因,会话状态,继承截断):
        '成功结算一次发送'
        if 自身.已结算:
            return
        自身.已结算=True
        读出=自身.输出.快照()
        自身.结果值={#别的包按这些键读
            'viewport':读出.文本,
            'waitReason':等待原因,
            'sessionStatus':会话状态.成字典(),
            'truncated':读出.已截断 or 继承截断,#自身或回滚截断
        }
        自身.完成事件.set()

    def 失败结算(自身,错误):
        '失败结算'
        if 自身.已结算:
            return
        自身.已结算=True
        if isinstance(错误,BaseException):
            自身.失败值=错误
        else:
            自身.失败值=RuntimeError(str(错误))
        自身.完成事件.set()

    def 读取输出(自身):
        '消费自上次调用以来产出的输出'
        return 自身.输出.消费()

    def 设初始前台(自身,前台):
        """记下写入前的前台进程组与等待态。
        前台是 dict
        """
        自身.初始前台进程组=前台['processGroupId']
        自身.初始前台已离开等待=前台['inputWaiting'] is not True#当时没在等输入则已离开

    def 接受标准输入等待(自身,进程组,等待中):
        '同一进程组仍可能暴露写入前就有的等待；离开过写入前的等待后，再回来才算写后证据'
        if 进程组!=自身.初始前台进程组:
            return 等待中
        if not 等待中:
            自身.初始前台已离开等待=True
        return 等待中 and 自身.初始前台已离开等待

class 本地PTY会话:
    '包着一次提供方拥有的终端进程的后端会话'
    def __init__(自身,终端句柄,配置):
        '终端句柄是对象；配置是 dict'
        自身.motd=''
        自身.终端=终端句柄
        自身.配置=配置
        自身.pid=终端句柄.pid
        自身.解码器=codecs.getincrementaldecoder('utf-8')()
        自身.清洗器=终端清洗器(配置['maxReadBytes'])
        自身.回滚=有界文本缓冲(配置['scrollbackMaxBytes'],配置['scrollbackLines'])
        自身.输出已结束=threading.Event()
        自身.状态值=终端状态('running')
        #一次发送的槽、轮询和提示符证据，发送结束前都留在这次会话上
        自身.活动=None
        自身.活动定时器=None
        自身.活动截止定时器=None
        自身.活动写入=None
        自身.轮询就绪=None
        自身.轮询中=False
        自身.见过提示符=False
        自身.见过提示符文本=False
        自身.提示符尾巴=''
        自身.壳进程组=None
        自身.初始化中=False
        自身.最近输出时刻=当前毫秒()
        自身.关闭中=False
        自身.关闭事件=None
        自身.关闭错误=None
        自身.活动写入成功=False
        自身.传输失败=None
        输出=终端句柄.输出
        输出.监听('data',自身.终端数据时)
        输出.一次('end',自身.终端结束时)
        输出.一次('error',自身.终端出错时)
        自身.完成=threading.Event()
        def 监视进程():
            '等进程结局，再等输出结束，然后走退出'
            try:
                终端句柄.done.wait()
                结局=终端句柄.退出事实[0]
            except BaseException as 错误:
                自身.传输失败时(错误)
                自身.完成.set()
                return
            自身.输出已结束.wait()
            try:
                自身.退出时(结局)
            except Exception as 错误:
                自身.传输失败时(错误)
            自身.完成.set()
        工作线程(target=监视进程,daemon=True).start()

    def 初始化(自身):
        '用与后续发送相同的就绪约定捕获启动输出。就绪后返回；退出或就绪超时则抛出'
        自身.初始化中=True
        try:
            请求={'text':'','submit':False}
            操作=自身.开始发送(请求)
            操作.done.wait()
            if 操作.失败值 is not None:
                raise 操作.失败值
            结果=操作.结果值
            if 结果['waitReason']=='session_exit':
                raise 终端bash错误('PTY shell 在启动过程中退出了')
            if 结果['waitReason']=='timeout':
                raise 终端bash错误('PTY shell 在启动超时前没有就绪')
            自身.motd=结果['viewport']
        finally:
            自身.初始化中=False

    def 开始发送(自身,请求):
        """开始一次发送；已有活动发送则拒绝。
        请求是 dict
        """
        if 自身.关闭中:
            raise 终端bash错误('PTY 会话正在关闭')
        if 自身.状态值.种类=='exited':
            raise 终端bash错误('PTY 会话已经退出')
        if 自身.活动 is not None:
            if 自身.活动写入 is not None:
                排空='，正在排空写入'
            else:
                排空=''
            raise 终端错误(f'PTY 会话已有活动发送{排空}')
        操作=本地发送操作(
            自身.配置['maxReadBytes'],
            当前毫秒(),
        )
        自身.活动=操作
        自身.清除就绪证据()
        def 启动写入():
            '异步开始写入'
            自身.开始写入(操作,请求)
        工作=工作线程(target=启动写入)
        工作.daemon=True
        工作.start()
        return 操作

    def 开始写入(自身,操作,请求):
        '先探前台再写入，再进入就绪轮询'
        前台=None
        try:
            前台=自身.终端.检查前台()
        except BaseException as 错误:
            if 自身.活动 is 操作 and not 自身.关闭中:
                自身.失败活动发送(错误)
            return
        #槽已换人或正在关闭就停；写完如果这次发送还在，才开始轮询
        try:
            if 自身.活动 is not 操作 or 自身.关闭中:
                return
            if 前台 is not None:
                操作.设初始前台(前台)
            输入=请求['text']+('\r' if 请求['submit'] else '')
            if len(输入)>0:
                自身.清除就绪证据()
                自身.活动写入=True
                try:
                    自身.终端.写入(输入)
                finally:
                    自身.活动写入=None
            if 自身.活动 is 操作 and 操作.已结算:
                自身.清除活动发送槽()
                return
            if 自身.活动 is 操作 and not 自身.关闭中:
                自身.轮询就绪=操作
                自身.安排轮询(操作)
        except BaseException as 错误:
            if 自身.活动 is 操作 and not 自身.关闭中:
                if 操作.已结算:
                    自身.清除活动发送槽()
                else:
                    自身.失败活动发送(错误)

    def 清除就绪证据(自身):
        '清除就绪证据'
        自身.最近输出时刻=当前毫秒()
        自身.见过提示符=False
        自身.见过提示符文本=False
        自身.提示符尾巴=''

    def 读取回滚(自身,请求):
        """读一页回滚。
        请求是 dict
        """
        快照=自身.回滚.快照()
        行列表=快照.文本.split('\n')
        总行=0 if len(快照.文本)==0 else len(行列表)
        偏移=请求['offset'] if 'offset' in 请求 else 0
        行数=请求['count'] if 'count' in 请求 else 500
        #bool 是 int 的子类，先排除再要求合法整数
        if isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0:
            raise 终端bash错误('回滚偏移必须是非负整数')
        if isinstance(行数,bool) or not isinstance(行数,int) or 行数<=0:
            raise 终端bash错误('回滚行数必须是正整数')
        if 偏移>=总行:
            return {'text':'','totalLines':总行,'lineBegin':偏移,'lineEnd':偏移,'truncated':快照.已截断}
        结束=总行-偏移
        开始=max(0,结束-行数)
        请求文本='\n'.join(行列表[开始:结束])
        有界文本=保留utf8尾部字节(请求文本,自身.配置['maxReadBytes'])
        返回行=0 if len(有界文本)==0 else len(有界文本.split('\n'))
        return {
            'text':有界文本,
            'totalLines':总行,
            'lineBegin':偏移,
            'lineEnd':偏移+返回行,
            'truncated':快照.已截断 or len(有界文本)<len(请求文本),
        }

    def 状态(自身):
        '当前状态快照'
        return 自身.状态值.成字典()#别的包按原键读

    def 关闭(自身,原因):
        '关闭会话。进行中的关闭会等它结束，失败则抛出'
        自身.关闭中=True
        if 自身.关闭事件 is not None:
            自身.关闭事件.wait()
            if 自身.关闭错误 is not None:
                raise 自身.关闭错误
            return None
        自身.关闭事件=threading.Event()
        try:
            自身.关闭一次(原因)
        except BaseException as 错误:
            #失败留给正在等这次关闭的人
            自身.关闭错误=错误
            自身.失败活动发送(错误)
            自身.关闭事件.set()
            raise
        自身.关闭事件.set()
        return None

    def 终端数据时(自身,分片):
        '终端数据到达'
        if isinstance(分片,str):
            字节=分片.encode('utf-8')
        else:
            字节=分片
        自身.数据时(自身.解码器.decode(字节,False))

    def 终端结束时(自身,*位置参数):
        '输出结束'
        自身.数据时(自身.解码器.decode(b'',True))
        自身.追加输出(自身.清洗器.冲掉())
        自身.输出已结束.set()

    def 终端出错时(自身,错误):
        '输出出错'
        自身.传输失败时(错误)
        自身.输出已结束.set()

    def 数据时(自身,数据):
        '处理一段解码文本'
        清洗结果=自身.清洗器.推入(数据)
        自身.追加输出(清洗结果.文本)
        if 清洗结果.提示符:
            #迟到的提示符标记算进当前这次发送，尾巴从标记后重计
            自身.见过提示符=True
            自身.提示符尾巴=''
            自身.最近输出时刻=当前毫秒()
        if 自身.见过提示符 and 清洗结果.提示符尾巴 is not None:
            剩余=max(0,len(受控提示符)+1-len(自身.提示符尾巴))
            尾巴=清洗结果.提示符尾巴
            自身.提示符尾巴+=尾巴[:剩余]
            if len(尾巴)>剩余:
                自身.提示符尾巴=受控提示符+'\0'#多出来的字符用空字节毒化，避免认成受控提示符
            自身.见过提示符文本=自身.提示符尾巴==受控提示符

    def 退出时(自身,结局):
        """进程退出后结算活动发送。
        结局是 dict
        """
        if 自身.传输失败 is not None:
            return
        自身.状态值=终端状态('exited',结局['exitCode'],结局['signal'])
        自身.结算活动('session_exit')

    def 传输失败时(自身,错误):
        '传输失败当作退出并失败活动发送。不终止进程，等它自己结束'
        失败=错误 if isinstance(错误,BaseException) else 终端bash错误(str(错误))
        if 自身.传输失败 is None:
            自身.传输失败=失败
        自身.状态值=终端状态('exited')
        自身.失败活动发送(失败)

    def 追加输出(自身,文本):
        '追加到回滚与活动发送'
        if len(文本)==0:
            return
        自身.最近输出时刻=当前毫秒()
        自身.回滚.追加(文本)
        if 自身.活动 is not None:
            自身.活动.追加(文本)

    def 安排轮询(自身,操作,延迟毫秒=None):
        '安排一轮就绪轮询'
        if 延迟毫秒 is None:
            延迟毫秒=自身.配置['pollIntervalMs']
        if 自身.活动 is not 操作 or 自身.轮询中:
            return
        清除定时器(自身.活动定时器)
        槽=[None]#定时器槽；自身.活动定时器按身份共享这个单元，不能换成 nonlocal
        自身.活动定时器=槽
        def 到期():
            '到期后探测就绪'
            if 自身.活动定时器 is not 槽:
                return
            自身.活动定时器=None
            自身.探测就绪(操作)
        if 延迟毫秒<=0:
            延迟毫秒=1#排期不接受非正延迟，原 0 秒表示尽快
        取消=安排定时(到期,延迟毫秒)
        if 自身.活动定时器 is 槽:
            槽[0]=取消
        else:
            取消()

    def 探测就绪(自身,操作):
        '探一次就绪条件'
        if 自身.活动 is not 操作 or 自身.轮询中:
            return
        自身.轮询中=True
        try:
            if 自身.状态值.种类=='exited':
                自身.结算活动('session_exit')
                return
            前台=自身.终端.检查前台()
            if 自身.活动 is not 操作 or 自身.关闭中:
                return
            静默=当前毫秒()-自身.最近输出时刻
            if 自身.见过提示符 and 前台 is not None and 自身.壳进程组 is None:
                自身.壳进程组=前台['processGroupId']
            if (自身.见过提示符 and 自身.见过提示符文本 and 静默>=自身.配置['pollIntervalMs']
                and 前台 is not None and 前台['processGroupId']==自身.壳进程组):
                自身.结算活动('stdin_read')
                return
            经过毫秒=当前毫秒()-操作.开始时刻
            启动已有输出=(not 自身.初始化中) or not 自身.回滚.为空#启动期须已有输出
            接受等待=启动已有输出 and 前台 is not None and 操作.接受标准输入等待(前台['processGroupId'],前台['inputWaiting'] is True)
            if 经过毫秒>=自身.配置['exactProbeAfterMs'] and 接受等待:
                自身.结算活动('stdin_read')
                return
            #提示符候选可能与bash的前台交接竞态；静默仍是等待shell所有权的边界
            交接宽限=自身.配置['handoffGraceMs'] if 自身.见过提示符 else 0
            if 启动已有输出 and 静默>=自身.配置['idleSilenceMs']+交接宽限:
                自身.结算活动('inferred_idle')
        except BaseException as 错误:
            if 自身.活动 is 操作 and not 自身.关闭中:
                自身.失败活动发送(错误)
        finally:
            自身.轮询中=False
            活动=自身.活动
            if 活动 is not None and 自身.轮询就绪 is 活动:
                自身.安排轮询(活动)

    def 结算活动(自身,等待原因,保留所有权=False):
        '结算活动发送'
        操作=自身.活动
        if 操作 is None:
            return
        回滚截断=自身.回滚.已截断
        if 保留所有权:#超时且写入仍在飞时保留槽
            自身.停轮询()
        else:
            自身.清除活动发送槽()
        操作.结算(等待原因,自身.状态值,回滚截断)

    def 停轮询(自身):
        '停全部发送计时'
        自身.停就绪轮询()
        清除定时器(自身.活动截止定时器)
        自身.活动截止定时器=None

    def 停就绪轮询(自身):
        '停就绪轮询'
        清除定时器(自身.活动定时器)
        自身.活动定时器=None
        自身.轮询就绪=None

    def 清除活动发送槽(自身):
        '放掉活动发送槽'
        自身.停轮询()
        自身.轮询就绪=None
        自身.活动=None

    def 失败活动发送(自身,错误):
        '失败活动发送'
        操作=自身.活动
        if 操作 is None:
            return
        自身.清除活动发送槽()
        操作.失败结算(错误)

    def 关闭一次(自身,原因):
        '停轮询，等进程自己结束，再按会话退出结算并摘监听。传输失败则抛出'
        自身.停轮询()
        自身.完成.wait()
        自身.结算活动('session_exit')
        输出=自身.终端.输出
        输出.取消监听('data',自身.终端数据时)
        输出.取消监听('end',自身.终端结束时)
        输出.取消监听('error',自身.终端出错时)
        if 自身.传输失败 is not None:
            if isinstance(自身.传输失败,BaseException):
                raise 自身.传输失败
            raise RuntimeError(str(自身.传输失败))
