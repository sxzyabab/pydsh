import threading,uuid
from ...内核.会话 import 会话标识
from ...sdk.sdk客户端 import DeepSeekHarness
from ..子智能体 import 子智能体没有目录
默认关闭超时毫秒=10000
默认处置eof宽限毫秒=6000
默认处置宽限毫秒=3000

__all__=['默认关闭超时毫秒','默认处置eof宽限毫秒','默认处置宽限毫秒','启动sdk运行']

class sdk运行:
    'SDK 一次性跑。线协议键是 id 等，拆除只走销毁'
    def __init__(自身,标识,结果,拆除):
        '记下身份、结果门与拆除闭包'
        自身.id=标识
        自身.localAgent=None#远程无本地智能体
        自身.result=结果
        自身._拆除=拆除

    def 销毁(自身):
        '阻塞到后台结果写完，再关一次装备。失败抛出，成功返回结果'
        return 自身._拆除()

def 启动sdk运行(请求,规格):
    '用深求装备驱动一个独立子运行时。请求与规格为 dict；父为智能体对象'
    #工作目录优先用规格，没有则取父会话头
    父智能体=请求['parent']
    if 'cwd' in 规格 and 规格['cwd'] is not None:
        工作目录=规格['cwd']
    else:
        父头=父智能体.session.header
        工作目录=父头['cwd'] if 'cwd' in 父头 else None
    if 工作目录 is None:
        raise 子智能体没有目录('subagent-dsh-sdk: 父会话没有 cwd')
    #子运行按规格拉起，结果由后台线程写入结果门
    子标识=会话标识(str(uuid.uuid4()))
    装备选项={
        'launch':{'dshHome':规格['dshHome'],'env':规格['env'] if 'env' in 规格 else {}},
        'cwd':工作目录,
        'provider':规格['provider'] if 'provider' in 规格 else 'deepseek-official',
        'model':规格['model'] if 'model' in 规格 else 'deepseek-v4-flash',
    }
    if 'maxTokens' in 规格 and 规格['maxTokens'] is not None:
        装备选项['maxTokens']=规格['maxTokens']
    装备=DeepSeekHarness(装备选项)
    提示=请求['prompt']
    结果门={'完成':threading.Event(),'值':None,'错误':None}#后台线程写，调用方等
    def 工作者():
        '后台握手、跑一轮并关闭装备'
        try:
            装备.启动运行时()
            会话=装备.打开会话(str(子标识))
            输出=会话.运行提示(提示)
            结果门['值']={'output':[{'type':'text','text':str(输出)}],'stopReason':'completed'}
        except BaseException as 错误:
            结果门['错误']=错误
        finally:#成败都放开等结果的一方
            装备.关闭()
            结果门['完成'].set()
    threading.Thread(target=工作者,daemon=True).start()
    def 拆除():
        '等到结果写完后再关一次装备'
        结果门['完成'].wait()
        装备.关闭()
        if 结果门['错误'] is not None:
            错误=结果门['错误']
            if isinstance(错误,BaseException):
                raise 错误
            raise RuntimeError(str(错误))
        return 结果门['值']
    return sdk运行(子标识,结果门,拆除)
