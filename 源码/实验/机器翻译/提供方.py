'匿名端点协议、有界 JSON 读取和中文语言标签。配方是去掉本提供方查询键之后的端点指纹'
from __future__ import annotations
lazy import json
lazy from http import client as 超文本
lazy from urllib.parse import parse_qsl as 解析查询项,urlencode as 编码查询串,urlsplit as 拆网址,urlunsplit as 拼网址
lazy from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
lazy from ...工具.超时 import 到点句柄,超时取值工具
lazy from .异常 import 翻译错误
lazy from .类型 import 匿名请求报文,谷歌翻译规格,必应翻译规格
lazy from .配置 import 翻译配置

__all__=['匿名翻译线路']


class 匿名翻译线路:
    '谷歌和必应匿名端点的协议转换、配方与有界请求'
    def __init__(自身,配置:翻译配置):
        '记下规范化配置'
        自身.配置=配置

    def 生成配方(自身,规格:object)->str:
        '协议修订加上去掉本提供方自有查询键之后的端点指纹'
        if not isinstance(规格,(谷歌翻译规格,必应翻译规格)):
            raise ValueError('匿名翻译线路只接受谷歌或必应规格')
        地址=自身.配置.匿名端点(规格.提供方)
        剩余=自身.改写查询(地址,删除=规格.自有查询键)
        return 紧凑json编码([规格.协议名,摘要十六进制(剩余)])

    @staticmethod
    def 改写查询(地址:str,删除:tuple=(),设置:tuple=())->str:
        '删掉指定查询键，再按给定顺序写入；路径为空时补成根路径'
        拆开=拆网址(地址)
        待删键=set(删除)
        原查询项=[(查询键,查询值) for 查询键,查询值 in 解析查询项(拆开.query,keep_blank_values=True) if 查询键 not in 待删键]
        查询设置=dict(设置)
        见过的键=set()
        新查询项=[]
        for 查询键,查询值 in 原查询项:
            if 查询键 in 查询设置:
                if 查询键 not in 见过的键:
                    新查询项.append((查询键,查询设置[查询键]))
                    见过的键.add(查询键)
            else:
                新查询项.append((查询键,查询值))
        for 查询键,查询值 in 设置:
            if 查询键 not in 见过的键:
                新查询项.append((查询键,查询值))
                见过的键.add(查询键)
        路径=拆开.path if len(拆开.path)>0 else '/'
        return 拼网址((拆开.scheme,拆开.netloc,路径,编码查询串(新查询项),''))

    def 构造请求(自身,规格:object)->匿名请求报文:
        '拼出不带凭据的匿名请求；谷歌走表单，必应走 JSON 数组'
        if not isinstance(规格,(谷歌翻译规格,必应翻译规格)):
            raise ValueError('匿名翻译线路只接受谷歌或必应规格')
        来源=规格.改写语言标签(规格.源语言)
        目标=规格.改写语言标签(规格.目标语言)
        地址=自身.配置.匿名端点(规格.提供方)
        if isinstance(规格,谷歌翻译规格):
            清除后=自身.改写查询(地址,删除=规格.自有查询键)
            正文=编码查询串((('client','gtx'),('sl',来源),('tl',目标),('dt','t'),('q',规格.文本))).encode('utf-8')
            return 匿名请求报文(清除后,正文,(('content-type','application/x-www-form-urlencoded'),))
        设置=(('to',目标),('isEnterpriseClient','false'))
        if 来源!='auto':
            设置=(('from',来源),)+设置
        地址=自身.改写查询(地址,删除=('from',) if 来源=='auto' else (),设置=设置)
        正文=紧凑json编码([规格.文本]).encode('utf-8')
        return 匿名请求报文(地址,正文,(('content-type','application/json'),))

    def 生成无效响应错误(自身,规格:object)->翻译错误:
        '响应结构不符合该端点'
        return 翻译错误(规格.提供方+' 返回了无效的翻译响应')

    def 解析译文(自身,载荷:object,规格:object)->str:
        '从谷歌分段或必应 translations[0].text 取出译文'
        if not isinstance(载荷,list):
            raise 自身.生成无效响应错误(规格)
        if len(载荷)==0:
            raise 自身.生成无效响应错误(规格)
        第一=载荷[0]
        if isinstance(规格,谷歌翻译规格):
            if not isinstance(第一,list) or len(第一)==0:
                raise 自身.生成无效响应错误(规格)
            片段=[]
            for 译文段 in 第一:
                if not isinstance(译文段,list):
                    raise 自身.生成无效响应错误(规格)
                文本=译文段[0] if len(译文段)>0 else None
                if not isinstance(文本,str):
                    raise 自身.生成无效响应错误(规格)
                片段.append(文本)
            return ''.join(片段)
        if isinstance(规格,必应翻译规格):
            if not isinstance(第一,dict) or 'translations' not in 第一 or not isinstance(第一['translations'],list):
                raise 自身.生成无效响应错误(规格)
            if len(第一['translations'])==0:
                raise 自身.生成无效响应错误(规格)
            译文记录=第一['translations'][0]
            if not isinstance(译文记录,dict) or 'text' not in 译文记录 or not isinstance(译文记录['text'],str):
                raise 自身.生成无效响应错误(规格)
            return 译文记录['text']
        raise ValueError('匿名翻译线路只接受谷歌或必应规格')

    def 发送请求(自身,请求:匿名请求报文,规格:object)->bytes:
        '不跟随重定向、不带 Cookie；3xx 当请求失败，超限在读完之前关掉'
        #建连接并 POST，不跟随重定向
        拆开=拆网址(请求.地址)
        连接类=超文本.HTTPSConnection if 拆开.scheme=='https' else 超文本.HTTPConnection
        连接=连接类(拆开.hostname,拆开.port,timeout=自身.配置.超时毫秒/1000.0)
        try:
            路径=拆开.path if len(拆开.path)>0 else '/'
            if len(拆开.query)>0:
                路径=路径+'?'+拆开.query
            连接.request('POST',路径,body=请求.正文,headers=请求.生成报文头())
            响应=连接.getresponse()
            状态=响应.status
            #3xx 与非 2xx 在读正文前关掉
            if 300<=状态<400:
                响应.close()
                raise OSError('redirect refused')
            if 状态<200 or 状态>=300:
                响应.close()
                raise 翻译错误(f'{规格.提供方} 翻译失败（HTTP {状态}）')
            #超限在拼完整正文之前关掉
            响应块列表=[]
            字节数=0
            上限=自身.配置.最大响应字节
            while True:
                响应块=响应.read(8192)
                if len(响应块)==0:
                    break
                字节数=字节数+len(响应块)
                if 字节数>上限:
                    响应.close()
                    raise 翻译错误(f'{规格.提供方} 翻译响应超过 {上限} 字节')
                响应块列表.append(响应块)
            return b''.join(响应块列表)
        finally:
            try:
                连接.close()
            except OSError:
                pass#连接已不可用，关闭失败不影响已读出的结果

    def 翻译文本(自身,规格:object)->str:
        '不带 Cookie、凭据和回退；空文本直接返回空串'
        with 到点句柄.建立截止(自身.配置.超时毫秒,'TRANSLATION_TIMEOUT') as 时限:
            try:
                到点原因=超时取值工具.取超时原因(时限,'TRANSLATION_TIMEOUT')
                if 到点原因 is not None:
                    raise 到点原因
                if 规格.文本=='':
                    return ''
                请求=自身.构造请求(规格)
                原始=自身.发送请求(请求,规格)
                try:
                    载荷=json.loads(原始.decode('utf-8','replace'))
                except (UnicodeError,json.JSONDecodeError,ValueError):
                    raise 翻译错误(规格.提供方+' 返回了无效的翻译 JSON')
                到点原因=超时取值工具.取超时原因(时限,'TRANSLATION_TIMEOUT')
                if 到点原因 is not None:
                    raise 到点原因
                return 自身.解析译文(载荷,规格)
            except Exception as 错误:
                到点原因=超时取值工具.取超时原因(时限,'TRANSLATION_TIMEOUT')
                if 到点原因 is not None:
                    raise 翻译错误(f'{规格.提供方} 翻译在 {到点原因.timeoutMs} 毫秒后超时')
                到点原因=超时取值工具.取超时原因(时限,'TRANSLATION_TIMEOUT')
                if 到点原因 is not None:
                    raise 到点原因
                if isinstance(错误,翻译错误):
                    raise
                raise 翻译错误(规格.提供方+' 翻译请求失败')
