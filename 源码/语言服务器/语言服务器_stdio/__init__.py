import threading
from ...依赖.工具 import 聚合错误
from ...依赖.schemastery import 字符串字段,列表字段,字典字段,任意字段,数字字段
from ...语言服务器.语言服务器 import 语言服务器提供方非法,语言服务器已拆除
from ...语言服务器.语言服务器 import 语言服务器提供方标识
from ...工具.超时 import 定时器延迟上限毫秒
from .宿主 import 规范化工作区,读取宿主源
from .实例 import 语言服务器实例
from . import (
    内容长度帧,
    成帧,
    翻译,
    连接,
)

__all__=[
    '包名','lsp_stdio插件','配置模式','本地语言服务器提供方',
]

包名='@deepseek-ai/dsh-lsp-stdio'

本地服务器配置模式={
    'command':字符串字段(可空=False),
    'args':列表字段(字符串字段(),默认值=[]),
    'env':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
    'extensionToLanguage':字典字段(键值结构=(字符串字段(),字符串字段()),可空=False),
    'initializationOptions':任意字段(默认值=None),
    'configuration':任意字段(默认值=None),
    'maxMessageBytes':数字字段(默认值=16000000),
    'maxStderrBytes':数字字段(默认值=1000000),
    'maxDocumentBytes':数字字段(默认值=4000000),
    'shutdownTimeoutMs':数字字段(最大=定时器延迟上限毫秒,默认值=5000),
    'killGraceMs':数字字段(最大=定时器延迟上限毫秒,默认值=2000),
}

配置模式={
    'servers':字典字段(字典结构=本地服务器配置模式,可空=False),
}

def 汇总拆除失败(失败列表,消息):
    '等每一项兄弟都结算之后，才把拆除失败交出去。失败列表是异常列表；单次失败原样返回，多次失败聚合，没有失败返回 None'
    if len(失败列表)==1:
        return 失败列表[0]
    if len(失败列表)>1:
        return 聚合错误(失败列表,消息)
    return None

def 断言定时器(提供方标识,名称,整数值):
    '拒绝会被 Node 钳位、而不是按配置调度的定时器值。排除布尔'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1 or 整数值>定时器延迟上限毫秒:
        raise 语言服务器提供方非法('lsp-stdio: servers.'+str(提供方标识)+'.'+名称+' 必须是不超过 '+str(定时器延迟上限毫秒)+' 的正整数')

def 断言正整数(提供方标识,名称,整数值):
    '加载时拒绝非正或非整数配置值，让错误配置大声失败。排除布尔'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1:
        raise 语言服务器提供方非法('lsp-stdio: servers.'+str(提供方标识)+'.'+名称+' 必须是正整数')

def 校验服务器配置(提供方标识,服务器配置):
    '在任何一个提供方注册之前，校验一条服务器配置。服务器配置是 dict'
    断言定时器(提供方标识,'shutdownTimeoutMs',服务器配置['shutdownTimeoutMs'])
    断言定时器(提供方标识,'killGraceMs',服务器配置['killGraceMs'])#本包不拿它发信号，仍要拒绝钳位值
    断言正整数(提供方标识,'maxStderrBytes',服务器配置['maxStderrBytes'])
    断言正整数(提供方标识,'maxMessageBytes',服务器配置['maxMessageBytes'])
    断言正整数(提供方标识,'maxDocumentBytes',服务器配置['maxDocumentBytes'])

class 本地语言服务器提供方:
    '池化的通用提供方：每个规范工作区一个服务器进程，按需创建。配置是 dict'
    def __init__(自身,提供方标识,文件系统,配置,可执行,拉起器):
        '记下身份、扩展映射、文件系统与拉起器'
        自身.id=语言服务器提供方标识(提供方标识)
        自身.extensionToLanguage=配置['extensionToLanguage']
        自身.文件系统=文件系统
        自身.配置=配置
        自身.可执行=可执行
        自身.拉起器=拉起器
        自身.实例表={}
        自身.队列表={}
        自身.已拆除=False
        自身.飞行=set()#进行中查询的结束门，拆除要等它们
        自身.锁=threading.Lock()#和拆除互斥

    def 是否已拆除(自身):
        '读取拆除标志'
        return 自身.已拆除

    def 查询(自身,请求,信号=None):
        '新查询在拆除后拒绝。已经进门的查询做到结束，拆除不再把它打断。返回查询结果'
        结束门=threading.Event()
        #拆除和新查询互斥。已经进门的放进飞行，等它自己结束
        with 自身.锁:
            if 自身.是否已拆除():
                raise 语言服务器已拆除('lsp-stdio 提供方已拆除')
            自身.飞行.add(结束门)
        try:
            工作区=规范化工作区(自身.文件系统,请求['workspaceRoot'])
            工作区键=工作区['target']['targetKey']
            def 执行生命周期():
                '读源、打开、查询、关闭'
                源=读取宿主源(自身.文件系统,请求['filePath'],工作区,自身.配置['maxDocumentBytes'])
                实例=自身.获取实例(工作区键,工作区)
                try:
                    return 实例.查询(请求,源)
                except BaseException as 错误:
                    #进程自己停了就等它退出再丢槽，不发 shutdown
                    if 实例.已死:
                        实例.连接.关闭完成.wait()
                        实例.连接.等待进程树退出()
                        自身.若当前则驱逐(工作区键,实例)
                    if not 实例.是传输失败(错误):
                        raise 错误
                    if 自身.是否已拆除():#拆除后不再拉起替换进程
                        raise 错误
                    新实例=自身.获取实例(工作区键,工作区)
                    return 新实例.查询(请求,源)#传输失败时透明重试一次
            return 自身.入队(工作区键,None,执行生命周期)
        finally:
            结束门.set()
            with 自身.锁:
                自身.飞行.discard(结束门)

    def 入队(自身,工作区键,信号,运行):
        '为一个规范工作区串行化一次完整查询生命周期。运行在调用线程执行，返回它的结果'
        with 自身.锁:
            工作区锁=自身.队列表[工作区键] if 工作区键 in 自身.队列表 else None
            if 工作区锁 is None:
                工作区锁=threading.Lock()
                自身.队列表[工作区键]=工作区锁
        with 工作区锁:
            return 运行()

    def 获取实例(自身,工作区键,工作区):
        '返回或同步发布某个规范工作区的那一个实例'
        with 自身.锁:
            既有实例=自身.实例表[工作区键] if 工作区键 in 自身.实例表 else None
            if 既有实例 is not None:
                return 既有实例
            新建实例=自身.创建实例(工作区)
            自身.实例表[工作区键]=新建实例
            return 新建实例

    def 若当前则驱逐(自身,工作区键,实例):
        '仅当槽里仍是这个实例时才丢掉'
        with 自身.锁:
            if 工作区键 in 自身.实例表 and 自身.实例表[工作区键] is 实例:#后来换上的实例不动
                del 自身.实例表[工作区键]

    def 创建实例(自身,工作区):
        '组装实例规格并创建（握手惰性开始）'
        规格={
            'command':自身.可执行,
            'args':自身.配置['args'] if 'args' in 自身.配置 else [],
            'cwd':工作区['canonicalPath'],
            'workspaceUri':工作区['fileUrl'],
            'env':自身.配置['env'] if 'env' in 自身.配置 else {},
            'configuration':自身.配置['configuration'] if 'configuration' in 自身.配置 else None,
            'initializationOptions':自身.配置['initializationOptions'] if 'initializationOptions' in 自身.配置 else None,
            'maxMessageBytes':自身.配置['maxMessageBytes'],
            'maxStderrBytes':自身.配置['maxStderrBytes'],
            'shutdownTimeoutMs':自身.配置['shutdownTimeoutMs'],
            'killGraceMs':自身.配置['killGraceMs'],
        }
        return 语言服务器实例(规格,自身.拉起器)

    def 拆除全部(自身):
        '挡住新查询，等已经在跑的查询自己结束，再拆服务器。有失败则在全部结束后抛出'
        with 自身.锁:
            自身.已拆除=True
            待等=list(自身.飞行)#查询结束会改飞行，先复制
        for 结束门 in 待等:
            结束门.wait()
        with 自身.锁:
            活着=list(自身.实例表.values())
            自身.实例表.clear()
        失败列表=[]
        for 实例 in 活着:
            try:#一个失败不挡住其余
                实例.拆除()
            except BaseException as 错误:
                失败列表.append(错误)
        with 自身.锁:
            自身.队列表.clear()
        失败=汇总拆除失败(失败列表,'lsp-stdio 实例拆除失败')
        if 失败 is not None:
            raise 失败

class lsp_stdio插件:
    '注册已配置的 stdio LSP 提供方。加载时解析每一个可执行文件，再发布任何提供方。配置是 dict'
    依赖=['fs','lsp','subprocess']
    Config=配置模式

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置=自身.配置值
        服务器表=配置['servers'] if 'servers' in 配置 else {}
        条目表=list(服务器表.items()) if isinstance(服务器表,dict) else []
        if len(条目表)==0:
            raise 语言服务器提供方非法('lsp-stdio: servers 至少要有一台服务器')
        查找列表=[]
        #注册前并行解析。校验中途失败也要等已经发出的解析
        try:
            for 提供方标识,原始配置 in 条目表:
                if str(提供方标识).strip()=='':
                    raise 语言服务器提供方非法('lsp-stdio: 服务器 id 必须是非空字符串')
                服务器配置=原始配置#schema 已经填过默认值
                校验服务器配置(提供方标识,服务器配置)
                查找={'完成':threading.Event(),'提供方':None,'错误':None}
                查找列表.append(查找)
                def 执行解析(标识=提供方标识,配置值=服务器配置,查找结果=查找):
                    '解析可执行并构造提供方'
                    try:
                        可执行=上下文.subprocess.解析可执行文件(配置值['command'],配置值['env'] if 'env' in 配置值 else None,None)
                        def 拉起(规格):
                            '子进程拉起器'
                            return 上下文.subprocess.启动(规格)
                        查找结果['提供方']=本地语言服务器提供方(标识,上下文.fs,配置值,可执行,拉起)
                    except BaseException as 错误:
                        查找结果['错误']=错误
                    查找结果['完成'].set()
                threading.Thread(target=执行解析,daemon=True).start()
        except Exception as 错误:
            for 查找 in 查找列表:
                查找['完成'].wait()
            raise 错误
        提供方列表=[]
        首错=None
        for 查找 in 查找列表:
            查找['完成'].wait()
            if 查找['错误'] is not None and 首错 is None:#只保留第一份解析失败
                首错=查找['错误']
            elif 查找['提供方'] is not None:
                提供方列表.append(查找['提供方'])
        if 首错 is not None:
            raise 首错
        def 挂注册():
            '逐个注册，失败则回滚已发布的'
            拆除器列表=[]
            try:
                for 提供方 in 提供方列表:
                    拆除器列表.append(上下文.lsp.注册提供方(提供方))
            except BaseException as 错误:
                for 拆除 in reversed(拆除器列表):#后登记的先拆
                    拆除()
                raise 错误
            def 拆除全部():
                '先卸路由，再等提供方进程自己退出'
                for 拆除 in reversed(拆除器列表):
                    拆除()
                失败列表=[]
                for 提供方 in 提供方列表:
                    try:#一个失败不挡住其余
                        提供方.拆除全部()
                    except BaseException as 错误:
                        失败列表.append(错误)
                失败=汇总拆除失败(失败列表,'lsp-stdio 提供方拆除失败')
                if 失败 is not None:
                    raise 失败
            return 拆除全部
        上下文.副作用(挂注册,'lsp-stdio.registerProviders')

default=lsp_stdio插件
