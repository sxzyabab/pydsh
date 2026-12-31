'DeepSeek 请求鉴权（ctx.deepseekAuth）：按接受种类与计费选出凭证并签发请求头'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...凭据.凭据 import 凭证工具
lazy from ...工具.启动环境 import 启动环境工具
lazy from ...模型后端.llm import 密钥工具
lazy from . import (
    异常,
    类型,
)
lazy from .类型 import (
    鉴权请求,
    鉴权候选,
    未解析候选,
    签发授权,
    请求头项,
)
lazy from .异常 import (
    鉴权错误,
    鉴权请求非法,
    凭证非法,
    重复连接,
    连接未解析,
    部署错误,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .类型 import 部署连接

__all__=[
    '包名','deepseek鉴权','类型',
    '官方基址','默认密钥引用','部署环境变量',
    '凭据引用工具',
    '鉴权错误','鉴权请求非法','凭证非法','重复连接','连接未解析','部署错误',
]

包名='@deepseek-ai/dsh-deepseek-auth'

官方基址='https://api.deepseek.com'
默认密钥引用=凭证工具.凭证引用('DEEPSEEK_API_KEY')
部署环境变量='DEEPSEEK_BASE_URL'

################################ 凭据引用 ################################

class 凭据引用工具:
    '按已挂载的凭据服务或启动环境读引用。空值一律视为未配置'
    @staticmethod
    def 解析(上下文:上下文,引用:str)->str|None:
        '经已挂载的凭据服务读引用；未挂载时读启动环境。空值视为未配置'
        凭据服务=上下文.get('credentials')
        if 凭据服务 is not None:
            结果=凭据服务.解析(引用)
            if 结果 is None:
                return None
            return 结果.解析值
        条目=启动环境工具.取启动环境(上下文)[引用]
        if 条目 is None or 条目['value'] is None or len(条目['value'])==0:
            return None
        return 条目['value']

    @staticmethod
    def 已配置(上下文:上下文,引用:str)->bool:
        '与解析同一来源，只报是否已配置，不读值'
        凭据服务=上下文.get('credentials')
        if 凭据服务 is not None:
            return bool(凭据服务.描述(引用).已配置)
        条目=启动环境工具.取启动环境(上下文)[引用]
        return 条目 is not None and 条目['value'] is not None and len(条目['value'])>0

    @staticmethod
    def 不可用说明(原因:str,所有者:str,引用:str)->str:
        '已配置密钥无法放入请求头时的诊断；文案不含密钥本身'
        if 原因=='empty':
            缺陷=f'为空；请把 {引用} 设为原始密钥，或由启动环境提供'
        elif 原因=='illegalCharacters':
            缺陷=f'含有 HTTP 头无法携带的字符；请把 {引用} 设为原始密钥本身'
        else:
            raise 凭证非法(f'deepseek鉴权：未知的密钥拒绝原因 {原因}')
        return f'{所有者}：从 {引用} 解析到的 API 密钥{缺陷}'

################################ 鉴权服务 ################################
class deepseek鉴权(服务):
    '两种 DeepSeek 凭证种类共用的请求鉴权操作'
    def __init__(自身,上下文:上下文):
        '登记为 deepseekAuth'
        super().__init__(上下文,'deepseekAuth')
        自身._连接表={}

    def 连接(自身,种类:str,路由:str,连接读取:可调用)->可调用:
        '在 ctx.effect 内连接某模型路由插件声明的部署；返回拆除函数'
        if 种类 in 自身._连接表:
            raise 重复连接(f'deepseek鉴权：{种类} 部署已连接')
        自身._连接表[种类]=类型.种类连接(路由,连接读取)
        def 拆除():
            '去掉该种类连接。重复拆除是空操作，不抛错，交回 None'
            自身._连接表.pop(种类,None)
        return 拆除

    def 路由种类(自身,路由:str|None)->str|None:
        '某模型路由所计费的种类；未连接则 None'
        for 种类,已连 in 自身._连接表.items():
            if 已连.路由==路由:
                return 种类
        return None

    def 候选(自身,请求:dict)->list:
        '按计费顺序给出候选或未解析项；此处不读凭证存储'
        已校验=鉴权请求.从字典(请求)
        return [一项.转字典() for 一项 in 自身._收集候选(已校验)]

    def 鉴权(自身,请求:dict)->dict|None:
        '签发第一个有凭证的候选；前序候选已有凭证、读失败或未解析则不再读后续'
        for 一项 in 自身._收集候选(鉴权请求.从字典(请求)):
            if isinstance(一项,未解析候选):
                raise 连接未解析(
                    f'deepseek鉴权：{一项.种类} 的 {一项.未解析} 无法解析：{一项.错误!s}',
                    一项.错误,
                )
            授权=一项.解析()
            if 授权 is not None:
                return 授权
        return None

    def _收集候选(自身,请求:鉴权请求)->list:
        '按计费顺序收候选对象，接受列表之外的种类直接跳过'
        结果=[]
        for 种类 in 请求.计费顺序(自身.路由种类(请求.路由)):
            if not 请求.接受(种类):
                continue
            结果.extend(自身._候选于(种类,请求))
        return 结果

    def _候选于(自身,种类:str,请求:鉴权请求)->list:
        '把一种类绑到请求目的地；绝对地址不在部署源点下则没有候选'
        #连接覆盖优先，否则用已挂连接，都没有就用默认部署。读取回调抛什么无法预先枚举，一律收成未解析项
        try:
            连接=自身._连接于(种类,请求)
        except Exception as 错误:
            未解析='deployment' if isinstance(错误,部署错误) else 'connection'
            原因=错误.cause if isinstance(错误,部署错误) else 错误
            return [未解析候选(种类,未解析,原因)]
        #基址或绝对地址不是网址时算连接未解析；urlparse 只在端口与 IPv6 字面量上抛 ValueError
        try:
            端点=请求.目的地.端点于(连接.源点())
        except ValueError as 错误:
            return [未解析候选(种类,'connection',错误)]
        if 端点 is None:
            return []
        #密钥和账号各做一个候选
        if 种类=='api-key':
            return [自身._密钥候选(连接,端点,请求)]
        return [自身._账号候选(端点)]

    def _连接于(自身,种类:str,请求:鉴权请求)->部署连接:
        '这一种这次请求要用的部署：自带连接、已挂连接、默认部署，按此顺序'
        if 请求.自带连接 is not None:
            自带=请求.自带连接.取(种类)
            if 自带 is not None:
                return 自带
        if 种类 in 自身._连接表:
            return 类型.部署连接.解析(自身._连接表[种类].连接读取())
        return 自身._未连接(种类)

    def _未连接(自身,种类:str)->部署连接:
        '无模型路由插件连接时的默认部署。账号种类的部署地址取自启动环境'
        if 种类=='api-key':
            return 类型.部署连接(官方基址)
        条目=启动环境工具.取启动环境(自身.ctx)[部署环境变量]
        if 条目 is None or 条目['value'] is None or len(条目['value'])==0:
            return 类型.部署连接(官方基址)
        try:
            return 类型.部署连接.校验启动环境地址(条目['value'],部署环境变量)
        except ValueError as 错误:
            raise 部署错误(错误)

    def _密钥候选(自身,连接:部署连接,端点:str,请求:鉴权请求)->鉴权候选:
        '在连接引用下读 API 密钥并写入请求头'
        引用=连接.引用 if 连接.引用 is not None else 默认密钥引用
        所有者=连接.所有者 if 连接.所有者 is not None else 请求.消费者
        上下文=自身.ctx
        def 已配置()->bool:
            '不校验、不访问目的地，只问是否已配置'
            return 凭据引用工具.已配置(上下文,引用)
        def 解析()->dict|None:
            '释放密钥授权；未配置则 None'
            原始=凭据引用工具.解析(上下文,引用)
            if 原始 is None:
                return None
            检查=密钥工具.规范化密钥(原始)
            if not 检查.通过:
                raise 凭证非法(凭据引用工具.不可用说明(检查.原因,所有者,引用))
            头表=[]
            for 头名 in 请求.密钥头名:
                值=f'Bearer {检查.修剪后密钥}' if 头名=='authorization' else 检查.修剪后密钥
                头表.append(请求头项(头名,值))
            return 签发授权('api-key',端点,tuple(头表),引用).成字典()
        return 鉴权候选('api-key',端点,已配置,解析,引用)

    def _账号候选(自身,端点:str)->鉴权候选:
        '经账号服务签发端点凭证；未挂载账号服务则无凭证'
        上下文=自身.ctx
        def 已配置()->bool:
            '账号服务能否为该端点给出凭证'
            账号服务=上下文.get('deepseekAccount')
            if 账号服务 is None:
                return False
            return 账号服务.解析请求凭证(端点) is not None
        def 解析()->dict|None:
            '释放账号授权；未配置则 None'
            账号服务=上下文.get('deepseekAccount')
            if 账号服务 is None:
                return None
            凭证=账号服务.解析请求凭证(端点)
            if 凭证 is None:
                return None
            拒绝=凭证['reject'] if 'reject' in 凭证 and 凭证['reject'] is not None else None
            return 签发授权('account',端点,请求头项.成表(凭证['headers']),None,拒绝).成字典()
        return 鉴权候选('account',端点,已配置,解析)

default=deepseek鉴权
