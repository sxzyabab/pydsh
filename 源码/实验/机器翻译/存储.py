'经已有会话写入、与提供方无关的耐久翻译。翻译表按会话和身份记下还在写的尝试。身份键由提供方、原文、语言和配方合成'
import threading
from ...基础设施.通用工具 import 紧凑json编码
from ...工具.值 import 深相等json,是否安全整数
from ...内核.会话 import 解析插件记录
from ...内核.会话 import 是否普通记录
from ...会话.会话持久化 import 会话持久化未找到错误
from .异常 import 翻译错误,翻译会话未激活
__all__=['翻译存储']

请求类型='plugin:translator/request'
结果类型='plugin:translator/result'

def 需要会话():
    '没有可复用的耐久会话'
    return 翻译错误('翻译需要一份已有的耐久会话')

def 无效():
    '已存记录读不回来或对不上'
    return 翻译错误('已存翻译记录无效或不可用')

def 失败(错误):
    '未找到会话改成需要会话；翻译错误原样抛出；其余存储失败收成无效'
    if isinstance(错误,会话持久化未找到错误):
        raise 需要会话()
    if isinstance(错误,翻译错误):
        raise 错误
    raise 无效()

def 请求数据(记录值):
    '校验一条翻译请求记录的必填字符串'
    if not 是否普通记录(记录值):
        raise 无效()
    for 字段名 in ('provider','text','sourceLanguage','targetLanguage','recipe'):
        if not isinstance(记录值.get(字段名),str):
            raise 无效()
    if 'metadata' in 记录值 and not 是否普通记录(记录值['metadata']):
        raise 无效()
    记录={
        'provider':记录值['provider'],
        'text':记录值['text'],
        'sourceLanguage':记录值['sourceLanguage'],
        'targetLanguage':记录值['targetLanguage'],
        'recipe':记录值['recipe'],
    }
    if 'metadata' in 记录值:
        记录['metadata']=记录值['metadata']
    return 记录

def 身份键(身份):
    '提供方、原文、语言和配方合成的缓存键'
    return 紧凑json编码([身份['provider'],身份['text'],身份['sourceLanguage'],身份['targetLanguage'],身份['recipe']])

class 翻译存储:
    '命中缓存不需要活动会话；未命中才走当前写入者'
    def __init__(自身,上下文):
        '同一身份的并发尝试串成一队，卸载时等其他线程写完'
        自身.上下文=上下文
        自身.翻译表={}
        自身.表锁=threading.Lock()

        def 登记():
            '交出卸载时等待在途翻译的拆除器'
            def 拆():
                '不等待调用拆除的那条线程，避免死锁'
                本线程=threading.get_ident()
                with 自身.表锁:
                    待等=list(自身.翻译表.values())
                for 完成门,线程 in 待等:
                    if 线程!=本线程:
                        完成门.wait()
            return 拆

        上下文.副作用(登记)

    def 运行(自身,标识,身份,操作):
        '先读缓存；未命中要求活动会话，写完并读回对上才返回'
        #占住这个缓存键，同键的上一次尝试先结束
        持久化=自身.上下文.获取服务('sessionPersistence')
        缓存键=紧凑json编码([标识,身份键(身份)])
        完成=threading.Event()
        线程=threading.get_ident()
        with 自身.表锁:
            先前=自身.翻译表.get(缓存键)
            自身.翻译表[缓存键]=(完成,线程)
        写入=[]
        try:
            if 先前 is not None and 先前[1]!=线程:
                先前[0].wait()
            if 持久化 is None:
                raise 需要会话()

            def 当前():
                '持久化实例被换掉就不再使用旧身份'
                现在=自身.上下文.获取服务('sessionPersistence')
                if 现在 is None or getattr(现在,'identity',None) is not 持久化.identity:
                    raise 需要会话()

            try:
                #读缓存；未命中要求活动会话，写完再读回
                当前()
                if 持久化.观察(标识) is None:
                    raise 需要会话()
                当前()
                缓存=自身.查找(标识,身份,持久化,当前)
                当前()
                if 缓存 is not None:
                    return 缓存
                会话们=自身.上下文.获取服务('sessions')
                会话=None if 会话们 is None else 会话们.获取(标识)
                if 会话们 is None or 会话 is None:
                    raise 翻译会话未激活('未命中缓存的翻译需要一份活动会话')

                def 活着():
                    '活动会话对象被换掉则停止写入'
                    当前()
                    现在会话们=自身.上下文.获取服务('sessions')
                    if 现在会话们 is None or 现在会话们.获取(标识) is not 会话:
                        raise 需要会话()

                def 追加(类型,数据):
                    '写入、冲洗、再读回一条，对不上就当存储无效'
                    完成门=threading.Event()
                    写入.append(完成门)
                    try:
                        活着()
                        序号=会话.追加记录(类型,数据)
                        会话们.冲洗(会话)
                        活着()
                        读回事件=自身.读取(标识,持久化,活着,序号,1)
                        活着()
                        记录=None if len(读回事件)==0 else 解析插件记录(读回事件[0])
                        if 记录 is None or 记录['type']!=类型 or not 深相等json(读回事件[0]['data'],数据):
                            raise 无效()
                        return 序号
                    except Exception as 错误:
                        失败(错误)
                    finally:
                        完成门.set()

                def 请求(数据):
                    '分派前记下请求'
                    return 追加(请求类型,数据)

                def 结果(请求序号,文本):
                    '返回调用方之前记下译文'
                    追加(结果类型,{'requestSeq':请求序号,'text':文本})

                return 操作({'请求':请求,'结果':结果})
            except Exception as 错误:
                失败(错误)
        finally:
            #等本次写入的门，再把自己移出翻译表
            for 完成门 in 写入:
                完成门.wait()
            with 自身.表锁:
                当前项=自身.翻译表.get(缓存键)
                if 当前项 is not None and 当前项[0] is 完成:
                    del 自身.翻译表[缓存键]
            完成.set()

    def 读取(自身,标识,持久化,当前,起点=0,条数=None):
        '打开只读句柄，读完即关'
        当前()
        句柄=持久化.打开(标识,'read')
        try:
            当前()
            读回结果=句柄.读取事件切片(起点,条数)
            当前()
            return 读回结果['events']
        finally:
            句柄.关闭()

    def 查找(自身,标识,身份,持久化,当前):
        '同一身份保留最后一条成功译文'
        请求表={}
        结果表={}
        for 事件 in 自身.读取(标识,持久化,当前):
            记录=解析插件记录(事件)
            if 记录 is not None and 记录['type']==请求类型:
                请求表[记录['seq']]=请求数据(记录['data'])
            if 记录 is None or 记录['type']!=结果类型:
                continue
            数据=记录['data']
            序号=数据.get('requestSeq') if 是否普通记录(数据) else None
            if (not 是否普通记录(数据) or not 是否安全整数(序号) or 序号<0
                or not isinstance(数据.get('text'),str)):
                raise 无效()
            请求=请求表.get(数据['requestSeq'])
            if 请求 is None:
                raise 无效()
            结果表[身份键(请求)]=数据['text']
        return 结果表.get(身份键(身份))
