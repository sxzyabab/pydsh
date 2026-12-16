'一条 stdio JSON-RPC 连接。未决是按请求 id 挂起的回包；成帧坏了只停解码，不停进程'
import threading
from ..语言服务器 import 语言服务器内部错误,语言服务器协议错误
from .成帧 import 编码消息,消息解码器

def 收成错误(抛出值):
    '把未知抛出值强制成本缝错误。已是异常则原样'
    if isinstance(抛出值,BaseException):
        return 抛出值
    return 语言服务器内部错误(str(抛出值))

def 默认写连接消息(标准入,消息,完成):
    '向子进程 stdin 写一条成帧 JSON-RPC 消息'
    try:
        数据=编码消息(消息)
        标准入.write(数据)
        标准入.flush()
        完成(None)
    except BaseException as 错误:
        完成(收成错误(错误))

class 语言服务器连接:
    '绑到一个子进程上的活 JSON-RPC 端点。句柄是子进程包自造对象。规格是 dict'
    def __init__(自身,规格,拉起器,服务器请求处理器,写入器=None):
        '记下规格、拉起器、服务器请求回答器与可选写入器'
        自身.解码器=消息解码器(规格['maxMessageBytes'])
        自身.未决={}
        自身.下一标识=1
        自身.关闭原因=None
        自身.成帧已坏=False
        自身.服务器请求处理器=服务器请求处理器
        自身.写入器=写入器 if 写入器 is not None else 默认写连接消息
        自身.锁=threading.Lock()
        参数=规格['args'] if 'args' in 规格 else []#缺键才当空列表
        环境=规格['env'] if 'env' in 规格 else {}
        #宽限字段只放进规格，这条连接不发信号
        自身.句柄=拉起器({
            'argv':[规格['command'],*list(参数)],
            'cwd':规格['cwd'],
            'stdio':{
                'stdin':'pipe',
                'stdout':'pipe',
                'stderr':{'maxBytes':规格['maxStderrBytes']},
            },
            'graceMs':规格['killGraceMs'],
            'env':环境,
        })
        if 自身.句柄.stdin is None or 自身.句柄.stdout is None:
            raise 语言服务器内部错误('lsp-stdio: 子进程实现丢掉了管道协议流')
        自身.标准入=自身.句柄.stdin
        标准出=自身.句柄.stdout#读线程收尾前只用这一份
        自身.关闭完成=threading.Event()#进程退出后放开，事件本身不带拒绝
        def 关闭边界():
            '固化关闭原因并拒绝全部未决'
            with 自身.锁:
                if 自身.关闭原因 is None:
                    自身.关闭原因=语言服务器内部错误(自身.生成退出消息())
            自身.拒绝全部(自身.关闭原因)
            自身.关闭完成.set()
        def 等进程退出():
            '子进程退出事件放开后进入关闭边界'
            自身.句柄.done.wait()
            关闭边界()
        threading.Thread(target=等进程退出,daemon=True).start()
        #成帧坏了也继续读，免得管道写满把进程堵住。空字节才是 EOF
        def 读标准出():
            '后台读协议stdout直到EOF'
            try:
                while True:
                    输出块=标准出.read(65536)
                    if len(输出块)==0:
                        break
                    自身.处理标准出(输出块)
            except BaseException as 错误:#管道错误视为致命
                自身.失败(收成错误(错误))
        threading.Thread(target=读标准出,daemon=True).start()

    @property
    def pid(自身):
        '子进程 pid；拉起未产出 pid 时为 -1（发信号因此是空操作）'
        进程号=自身.句柄.pid
        return -1 if 进程号 is None else 进程号

    @property
    def 标准错误尾(自身):
        '保留的标准错误尾，用于失败服务器的诊断'
        标准错误收集=自身.句柄.collected
        if 标准错误收集 is None:
            return ''
        if 'stderr' not in 标准错误收集:
            return ''
        读出=标准错误收集['stderr'].自偏移读取(0)
        return 读出['text'] if 'text' in 读出 else ''

    @property
    def 已失败(自身):
        '传输是否已失败，即使子进程关闭事件尚未到达'
        return 自身.关闭原因 is not None

    def 失败于(自身,错误):
        '测试捕获到的错误是否为本连接保留的致命传输原因。按对象身份比较'
        return 自身.关闭原因 is 错误

    def 请求(自身,方法,参数):
        '发送一条请求并等到对端回包。错误响应、写入失败或连接关闭则抛出'
        回包门=threading.Event()
        盒子={}
        with 自身.锁:
            标识=自身.下一标识
            自身.下一标识=标识+1
            关闭原因=自身.关闭原因
            if 关闭原因 is None:
                自身.未决[标识]={'门':回包门,'盒子':盒子}
        if 关闭原因 is not None:
            raise 关闭原因
        try:
            自身.写入({'jsonrpc':'2.0','id':标识,'method':方法,'params':参数})
        except BaseException:#写入已经记下致命失败，这条不再等
            with 自身.锁:
                自身.未决.pop(标识,None)
            raise
        回包门.wait()
        if '错误' in 盒子:
            错误=盒子['错误']
            if isinstance(错误,BaseException):
                raise 错误
            raise RuntimeError(str(错误))
        return 盒子.get('值')

    def 通知(自身,方法,参数):
        '发送一条通知（无 id、无响应）。成帧写入完成后返回'
        自身.写入({'jsonrpc':'2.0','method':方法,'params':参数})

    def 等待进程树退出(自身,信号=None):
        '阻塞到所拥有的进程树已退出'
        return 自身.句柄.等待退出(信号)

    def 处理标准出(自身,输出块):
        '解码成帧并分派。成帧失败不再解码，未决请求一直等到进程自己退出'
        if 自身.成帧已坏:#坏了不再解码。读线程仍把字节读走
            return
        try:
            消息列表=自身.解码器.推入(输出块)
        except BaseException as 错误:
            自身.成帧已坏=True
            原因=收成错误(错误)
            with 自身.锁:
                if 自身.关闭原因 is None:#等进程自己退出时再拒绝未决
                    自身.关闭原因=原因
            return
        for 消息 in 消息列表:
            自身.分派(消息)

    def 分派(自身,消息):
        '按 JSON-RPC 形态分派。报文是 dict'
        if 消息 is None or isinstance(消息,dict) is False:
            return
        标识=消息['id'] if 'id' in 消息 else None
        方法=消息['method'] if 'method' in 消息 else None
        是整数标识=isinstance(标识,int) and isinstance(标识,bool) is False#bool 是 int 的子类
        if isinstance(方法,str) and (是整数标识 or isinstance(标识,str)):
            def 回答():
                '后台回答，免得写入阻塞在读线程里'
                参数=消息['params'] if 'params' in 消息 else None
                自身.处理服务器请求(标识,方法,参数)
            threading.Thread(target=回答,daemon=True).start()
            return
        if isinstance(方法,str):#这份宿主不处理服务器通知
            return
        if 是整数标识:
            自身.处理响应(标识,消息)

    def 处理服务器请求(自身,标识,方法,参数):
        '调用宿主处理器并写回响应；处理器拒绝或结果写不出去时改写错误响应，错误响应也写不出去则只留给连接记录的致命失败'
        def 写入错误响应(错误):
            '处理器拒绝：写方法未找到风格错误'
            消息=收成错误(错误).args[0] if 收成错误(错误).args else str(错误)
            try:
                自身.写入({'jsonrpc':'2.0','id':标识,'error':{'code':-32601,'message':消息}})#-32601 是方法未找到
            except BaseException:#连接已经因写入失败失效
                return
        try:
            结果=自身.服务器请求处理器(方法,参数)
        except BaseException as 错误:
            写入错误响应(错误)
            return
        try:
            自身.写入({'jsonrpc':'2.0','id':标识,'result':结果})
        except BaseException as 错误:#结果写不出去就改写错误响应
            写入错误响应(错误)

    def 处理响应(自身,标识,帧):
        '按 id 取出未决并结算。帧是 dict'
        with 自身.锁:
            任务=自身.未决.pop(标识,None)
        if 任务 is None:
            return
        if 'error' in 帧 and 帧['error'] is not None and isinstance(帧['error'],dict):
            错误=帧['error']
            消息=错误['message'] if 'message' in 错误 else None
            任务['盒子']['错误']=语言服务器协议错误(消息 if isinstance(消息,str) else '语言服务器错误响应')
            任务['门'].set()
            return
        任务['盒子']['值']=帧['result'] if 'result' in 帧 else None
        任务['门'].set()

    def 写入(自身,消息):
        '编码并写入 stdin。写入回调失败或已关闭则抛出，并记下致命失败'
        if 自身.关闭原因 is not None:
            raise 自身.关闭原因
        完成门=threading.Event()
        盒子={}
        def 完成(错误=None):
            '写入回调'
            if 错误 is not None:
                盒子['错误']=收成错误(错误)
                自身.失败(盒子['错误'])
            完成门.set()
        try:
            自身.写入器(自身.标准入,消息,完成)
        except BaseException as 错误:#有的写入器同步抛，不走回调
            失败=收成错误(错误)
            自身.失败(失败)
            raise 失败
        完成门.wait()
        if '错误' in 盒子:
            raise 盒子['错误']

    def 生成退出消息(自身):
        '退出关闭的错误消息；服务器写过标准错误时追加保留的尾'
        错误尾=自身.标准错误尾.strip()
        return '语言服务器已退出' if 错误尾=='' else '语言服务器已退出; stderr: '+错误尾

    def 失败(自身,错误):
        '只保留第一次原因'
        with 自身.锁:
            if 自身.关闭原因 is None:
                自身.关闭原因=错误
        自身.拒绝全部(错误)

    def 拒绝全部(自身,错误):
        '快照未决并逐条拒绝'
        with 自身.锁:
            等待中=list(自身.未决.values())#拒绝时回调会改未决，先复制
            自身.未决.clear()
        for 任务 in 等待中:
            任务['盒子']['错误']=错误
            任务['门'].set()

连接写入器=object
连接孵化器=object
