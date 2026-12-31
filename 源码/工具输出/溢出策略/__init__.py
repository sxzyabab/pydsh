'按 token 预算留下工具内容的头尾。文本可以切开，图像整块保留，全文可以再取回来'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from ...内核.工具 import 工具执行
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.token计数器 import 计价工具
lazy from ...模型后端.llm import 消息工具,附件引用工具
lazy from . import 持留,须知,异常
lazy from .持留 import 持留内容,持留结果
lazy from .须知 import 格式化溢出须知,含溢出须知
lazy from .异常 import 溢出策略错误
lazy from ..溢出 import 保存请求,溢出来源
lazy from ...工具.输出保留 import 省略量
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...内核.作用域 import 作用域载体

__all__=[
    '溢出策略配置','溢出策略插件',
    '持留','须知','异常',
    '溢出策略错误','持留内容','持留结果','格式化溢出须知','含溢出须知',
]


class 溢出策略配置(BaseModel):
    '溢出策略的配置。maxInlineTokens 缺席表示不修剪，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大内联令牌:int|None=Field(
        None,alias='maxInlineTokens',ge=0,
        description='内联保留的 token 上限，省略则不修剪')
空隙:dict={'type':'text','text':'\n\n[...]\n\n'}

def 可持留(内容:list)->bool:
    '只含文本和图像时才能按预算切开'
    return all(内容块['type']=='text' or 内容块['type']=='image' for 内容块 in 内容)

def 获取提供方和模型(执行:object)->tuple:
    '优先用这次请求头里的路由，没有再用智能体选项'
    智能体=执行.智能体
    if 智能体 is None:
        return None,None
    头=智能体.session.请求头()
    路由=None
    if type(头) is dict and 'config' in 头:
        路由=头['config']
    提供方=None
    模型=None
    if type(路由) is dict:
        if 'provider' in 路由:
            提供方=路由['provider']
        if 'model' in 路由:
            模型=路由['model']
    选项=智能体.options
    if 提供方 is None and type(选项) is dict and 'provider' in 选项:
        提供方=选项['provider']
    if 模型 is None and type(选项) is dict and 'model' in 选项:
        模型=选项['model']
    return 提供方,模型

class 溢出策略插件:
    '给已接受的工具结果和 PTC 日志副本按 token 上限留头尾'
    依赖=['tools']
    可选依赖=['llm','attachments','fs','spillStore']#缺哪个就少哪种能力，启动照常
    Config=溢出策略配置

    def __init__(自身,上下文:上下文,配置值:溢出策略配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        if 自身.配置值.最大内联令牌 is None:
            return
        最大令牌=自身.配置值.最大内联令牌

        def 定价(执行:object,图像表:list)->可调用:
            '给每张请求图和它的说明文字算 token。返回给单个块计价的函数'
            成本表={}
            if len(图像表)>0:
                提供方,模型=获取提供方和模型(执行)
                语言模型=上下文.获取服务('llm',False)
                计算器=None
                if 语言模型 is not None and 提供方 is not None and 模型 is not None:
                    计算器=语言模型.图片请求定价(提供方,模型)
                if not isinstance(计算器,dict) or 'priceImages' not in 计算器:
                    raise 溢出策略错误('当前模型没有图像 token 计价')
                价格表=计算器['priceImages'](图像表)
                if len(价格表)!=len(图像表):
                    raise 溢出策略错误('图像 token 计价返回的张数不一致')
                for 图像,价格 in zip(图像表,价格表):
                    成本表[id(图像)]=价格['visualTokens']+计价工具.内容([{'type':'text','text':价格['text']}])
            def 计价一块(内容块:dict)->int:
                if 内容块['type']=='image':
                    return 成本表[id(内容块)]
                return 计价工具.内容([内容块])
            return 计价一块

        def 全文(内容:list)->str:
            '按原顺序拼全文。图像的位置写成这次执行能读的附件路径'
            文本段列表=[]
            for 内容块 in 内容:
                if 内容块['type']=='text':
                    文本段列表.append(内容块['text'])
                    continue
                附件=上下文.获取服务('attachments',False)
                文件系统=上下文.获取服务('fs',False)
                访问=None
                if 附件 is not None and 文件系统 is not None:
                    访问=附件引用工具.解析图片附件访问(附件,文件系统.宿主路径转进程路径,内容块['attachment'])
                if 访问 is None:
                    编号=内容块['attachment']['attachmentId']
                    raise 溢出策略错误(f'图像 {编号} 没有可读的附件路径')
                路径=json.dumps(访问['readonlyPath'],ensure_ascii=False)
                类型=内容块['attachment']['mediaType']
                图像宽=内容块['attachment']['width']
                图像高=内容块['attachment']['height']
                文本段列表.append(f'\n[Image: {路径}; {类型}; {图像宽}x{图像高}. Use read_image to view it.]\n')
            return ''.join(文本段列表)

        def 约束(执行:object,内容:list,工具名:str,调用标识:object,标签:str)->list|None:
            '超预算就把全文存起来，只留头尾和须知。失败则保留原来的内容'
            #含有文本和图像以外的块时不切
            if not 可持留(内容):
                return None
            try:
                图像表=[内容块 for 内容块 in 内容 if 内容块['type']=='image']
                计价=定价(执行,图像表)
                合计=sum(计价(内容块) for 内容块 in 内容)
                if 合计<=最大令牌:
                    return None

                #超预算才把全文写入溢出存储
                智能体=执行.智能体
                if 智能体 is None:
                    raise 溢出策略错误(f'{工具名} {标签} 没有会话所有者')
                所有者=智能体.session.header['id']
                溢出存储=上下文.获取服务('spillStore',False)
                if 溢出存储 is None:
                    raise 溢出策略错误('没有加载溢出存储')
                引用=溢出存储.保存文本(保存请求(
                    所有者,
                    工具名+'.txt',
                    全文(内容),
                    溢出来源(标签,工具名,调用标识,'tool'),
                ))

                #扣掉须知和空隙后再留头尾，相邻文本块合并
                总字节=sum(len(内容块['text'].encode('utf-8')) for 内容块 in 内容 if 内容块['type']=='text')
                def 拼须知(字节数:int,计数:int)->dict:
                    return {'type':'text','text':格式化溢出须知(省略量('exact',字节数),引用,计数)}
                最坏=拼须知(总字节,len(图像表))
                预留=计价(空隙)+计价({'type':'text','text':'\n\n'+最坏['text']})
                if 计价(最坏)>最大令牌:
                    raise 溢出策略错误(f'{工具名} 的溢出须知超过了内联 token 上限')
                持留产物=持留内容(内容,max(0,最大令牌-预留),计价)
                页脚=拼须知(持留产物.省略字节,持留产物.省略图像)
                if len(持留产物.开头)+len(持留产物.结尾)==0:
                    结果=[页脚]
                else:
                    结果=list(持留产物.开头)+[空隙]+list(持留产物.结尾)+[{'type':'text','text':'\n\n'+页脚['text']}]
                合并=[]
                for 内容块 in 结果:
                    if 合并 and 内容块['type']=='text' and 合并[-1]['type']=='text':
                        合并[-1]['text']+=内容块['text']
                    elif 内容块['type']=='text':
                        合并.append(dict(内容块))
                    else:
                        合并.append(内容块)
                return 合并
            except Exception as 错误:
                上下文.日志.警告(f'溢出策略: {错误}；保留内联内容')
                return None

        def 约束工具结果(派发对象:作用域载体,执行:工具执行,结果:dict,下一步:可调用)->dict:
            '先让后面的策略决定，再约束已经接受的内容'
            决策=下一步()
            if 决策['kind']!='accept' or 'value' in 决策 or 执行.工具名=='read':
                return 决策
            内容=决策['content'] if 'content' in 决策 else 结果['content']
            有图像=any(内容块['type']=='image' for 内容块 in 内容)
            if 执行.父令牌 is not None and not 有图像:
                return 决策
            约束后内容=约束(执行,内容,执行.工具名,执行.调用号,'result' if 执行.父令牌 is None else 'dispatch')
            if 约束后内容 is None:
                return 决策
            附加=list(决策['additionalContexts']) if 'additionalContexts' in 决策 else []
            if 执行.父令牌 is not None and not 结果.get('isError') and 有图像 and not any(内容块['type']=='image' for 内容块 in 约束后内容):
                附加.append(消息工具.创建用户消息({'content':约束后内容,'source':{'kind':'ptc-mode'}}))
            接受={'kind':'accept','content':约束后内容}
            if 附加:
                接受['additionalContexts']=附加
            return 接受

        上下文.监听('tools/post-execute',约束工具结果,{'前置':True})

        def 约束派发日志(派发对象:作用域载体,派发:dict,下一步:可调用)->list:
            '约束 PTC 派发日志的副本'
            内容=下一步()
            return 约束(派发['exec'],内容,派发['name'],派发['subCallId'],'dispatch') or 内容

        上下文.监听('tools/ptc-dispatch-log',约束派发日志,{'前置':True})

default=溢出策略插件
