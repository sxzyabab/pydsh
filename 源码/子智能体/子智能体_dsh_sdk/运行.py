from __future__ import annotations
from collections.abc import Callable as 可调用
import threading,uuid
from concurrent.futures import Future as 未来
from ...内核.会话 import 会话标识
from ...sdk.sdk客户端 import DeepSeekHarness
from ..子智能体 import 子智能体没有目录,子智能体结果,子智能体启动请求
默认关闭超时毫秒=10000
默认处置eof宽限毫秒=6000
默认处置宽限毫秒=3000

__all__=['默认关闭超时毫秒','默认处置eof宽限毫秒','默认处置宽限毫秒','启动sdk运行']

class sdk运行:
    'SDK 一次性跑。线协议键是 id 等，拆除只走销毁'
    def __init__(自身,标识:object,结果:object,拆除:可调用):
        '记下身份、结果门与拆除闭包'
        自身.标识=标识
        自身.id=标识
        自身.localAgent=None#远程无本地智能体
        自身.result=结果
        自身._拆除=拆除

    def 销毁(自身)->object:
        '阻塞到后台结果写完，再关一次装备。失败抛出，成功返回结果'
        return 自身._拆除()

def 启动sdk运行(请求:子智能体启动请求,规格:dict)->sdk运行:
    '用深求装备驱动一个独立子运行时。规格为 dict；请求是启动请求对象'
    #工作目录优先用规格，没有则取父会话头
    父智能体=请求.父智能体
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
    提示=请求.提示
    结果门=未来()#后台线程写，调用方等
    def 工作者():
        '后台握手、跑一轮并关闭装备'
        try:
            装备.启动运行时()
            会话=装备.打开会话(str(子标识))
            输出=会话.运行提示(提示)
            结果门.set_result(子智能体结果(({'type':'text','text':输出.最终回复},),'completed'))
        except BaseException as 错误:
            结果门.set_exception(错误)
        finally:#成败都关装备
            装备.关闭()
    threading.Thread(target=工作者,daemon=True).start()
    def 拆除()->object:
        '等到结果写完后再关一次装备。失败也关装备，再把原错抛出'
        try:
            return 结果门.result()
        finally:
            装备.关闭()
    return sdk运行(子标识,结果门,拆除)
