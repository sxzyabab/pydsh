'DeepSeek 请求鉴权（ctx.deepseekAuth）：按接受种类与计费选出凭证并签发请求头'
from dataclasses import dataclass as 数据类
from urllib.parse import urlparse as 解析网址
from ...依赖.cordis import 服务
from ...凭据.凭据 import 凭证引用
from ...工具.启动环境 import 取启动环境
from ...模型后端.llm import 规范化密钥
from . import 类型
from .异常 import 鉴权错误,凭证非法,重复连接,连接未解析,部署错误

__all__=[
    '包名','deepseek鉴权',
    '官方基址','默认密钥引用','部署环境变量',
    '解析凭证引用','凭证引用已配置','不可用密钥说明',
    '鉴权错误','凭证非法','重复连接','连接未解析','部署错误','类型',
]

包名='@deepseek-ai/dsh-deepseek-auth'

官方基址='https://api.deepseek.com'
默认密钥引用=凭证引用('DEEPSEEK_API_KEY')
部署环境变量='DEEPSEEK_BASE_URL'
_未写=object()#可选键没写时的标记，成字典时不带这个键

@数据类(frozen=True)
class 种类连接:
    '一种类已经挂上的路由和连接读取。只在本服务里用'
    路由:object
    连接读取:object

@数据类(frozen=True)
class 未解析候选:
    '连接或部署读失败。交给调用方时再组回原键'
    种类:str
    未解析:str
    错误:object

    def 成字典(自身):
        '调用方按 kind、unresolved、error 读'
        return {'kind':自身.种类,'unresolved':自身.未解析,'error':自身.错误}

@数据类(frozen=True)
class 鉴权候选:
    '一种类的可解析候选。引用只在 api-key 上出现'
    种类:str
    端点:str
    已配置:object
    解析:object
    引用:object=_未写

    def 成字典(自身):
        '调用方按 kind、endpoint、configured、resolve 读；api-key 另有 reference'
        if 自身.引用 is _未写:
            return {'kind':自身.种类,'endpoint':自身.端点,'configured':自身.已配置,'resolve':自身.解析}
        return {'kind':自身.种类,'endpoint':自身.端点,'reference':自身.引用,'configured':自身.已配置,'resolve':自身.解析}

@数据类(frozen=True)
class 签发授权:
    '已经签发的请求凭证。拒绝回调只在账号种类上出现'
    种类:str
    端点:str
    头表:dict
    引用:object=_未写
    拒绝:object=_未写

    def 成字典(自身):
        '调用方按 kind、endpoint、headers 读；api-key 另有 reference，账号可有 reject'
        if 自身.种类=='api-key':
            return {'kind':'api-key','endpoint':自身.端点,'reference':自身.引用,'headers':自身.头表}
        结果={'kind':'account','endpoint':自身.端点,'headers':自身.头表}
        if 自身.拒绝 is not _未写:
            结果['reject']=自身.拒绝
        return 结果

def 解析凭证引用(上下文,引用):
    '经已挂载的凭据服务读引用；未挂载时读启动环境。空值视为未配置'
    凭据服务=上下文.get('credentials')
    if 凭据服务 is not None:
        结果=凭据服务.解析(引用)
        if 结果 is None:
            return None
        return 结果['value']
    条目=取启动环境(上下文).取(引用)
    if 条目 is None or 条目['value'] is None or len(条目['value'])==0:
        return None
    return 条目['value']

def 凭证引用已配置(上下文,引用):
    '与解析凭证引用同一来源，只报是否已配置'
    凭据服务=上下文.get('credentials')
    if 凭据服务 is not None:
        return bool(凭据服务.描述(引用)['configured'])
    条目=取启动环境(上下文).取(引用)
    return 条目 is not None and 条目['value'] is not None and len(条目['value'])>0

def 不可用密钥说明(原因,所有者,引用):
    '已配置密钥无法放入请求头时的诊断；文案不含密钥本身'
    if 原因=='empty':
        缺陷=f'为空；请把 {引用} 设为原始密钥，或由启动环境提供'
    elif 原因=='illegalCharacters':
        缺陷=f'含有 HTTP 头无法携带的字符；请把 {引用} 设为原始密钥本身'
    else:
        raise 凭证非法(f'deepseek鉴权：未知的密钥拒绝原因 {原因}')
    return f'{所有者}：从 {引用} 解析到的 API 密钥{缺陷}'

class deepseek鉴权(服务):
    '两种 DeepSeek 凭证种类共用的请求鉴权操作'
    def __init__(自身,上下文):
        '登记为 deepseekAuth'
        super().__init__(上下文,'deepseekAuth')
        自身._连接表={}

    def 连接(自身,种类,路由,连接读取):
        '在 ctx.effect 内连接某模型路由插件声明的部署；返回拆除函数'
        if 种类 in 自身._连接表:
            raise 重复连接(f'deepseek鉴权：{种类} 部署已连接')
        自身._连接表[种类]=种类连接(路由,连接读取)
        def 拆除():
            '去掉该种类连接'
            自身._连接表.pop(种类,None)
        return 拆除

    def 路由种类(自身,路由):
        '某模型路由所计费的种类；未连接则 None'
        for 种类,已连 in 自身._连接表.items():
            if 已连.路由==路由:
                return 种类
        return None

    def _收集候选(自身,请求):
        '按计费顺序收候选对象。公开的 候选 再组回原键'
        结果=[]
        for 种类 in 自身._排序(请求):
            if 种类 not in 请求['accepts']:
                continue
            结果.extend(自身._候选一项(种类,请求))
        return 结果

    def 候选(自身,请求):
        '按计费顺序给出候选或未解析项；此处不读凭证存储'
        return [一项.成字典() for 一项 in 自身._收集候选(请求)]

    def 鉴权(自身,请求):
        '签发第一个有凭证的候选；前序候选已有凭证、读失败或未解析则不再读后续'
        for 一项 in 自身._收集候选(请求):
            if type(一项) is 未解析候选:
                raise 连接未解析(
                    f'deepseek鉴权：{一项.种类} 的 {一项.未解析} 无法解析：{一项.错误!s}',
                    一项.错误,
                )
            授权=一项.解析()
            if 授权 is not None:
                return 授权
        return None

    def _排序(自身,请求):
        '计费先试的种类顺序，再由接受列表收窄'
        计费=请求['billing'] if 'billing' in 请求 and 请求['billing'] is not None else 'auto'
        if 计费!='auto':
            return [计费]
        路由种类值=自身.路由种类(请求['route'] if 'route' in 请求 else None)
        if 路由种类值=='account':
            return ['account','api-key']
        if 路由种类值=='api-key':
            return ['api-key']
        return ['api-key','account']

    def _候选一项(自身,种类,请求):
        '把一种类绑到请求目的地；绝对地址不在部署源点下则空'
        #连接覆盖优先，否则用已挂连接，都没有就用默认部署
        try:
            连接覆盖=请求['connections'] if 'connections' in 请求 and 请求['connections'] is not None else None
            if 连接覆盖 is not None and 种类 in 连接覆盖:
                连接=连接覆盖[种类]
            elif 种类 in 自身._连接表:
                连接=自身._连接表[种类].连接读取()
            else:
                连接=自身._未连接(种类)
        except Exception as 错误:
            未解析='deployment' if isinstance(错误,部署错误) else 'connection'
            原因=错误.cause if isinstance(错误,部署错误) else 错误
            return [未解析候选(种类,未解析,原因)]
        #目的地要落在部署源点上，绝对地址对不上就没有候选
        try:
            部署解析=解析网址(连接['baseURL'])
            部署源点=f'{部署解析.scheme}://{部署解析.netloc}'
            if 'path' in 请求['destination']:
                端点=部署源点+请求['destination']['path']
            else:
                目的=请求['destination']['url']
                目的解析=解析网址(目的)
                目的源点=f'{目的解析.scheme}://{目的解析.netloc}'
                含用户=(目的解析.username is not None and 目的解析.username!='') or (目的解析.password is not None and 目的解析.password!='')
                if 目的源点!=部署源点 or 含用户:
                    return []
                端点=目的
        except Exception as 错误:
            return [未解析候选(种类,'connection',错误)]
        #密钥和账号各做一个候选
        if 种类=='api-key':
            return [自身._密钥候选(连接,端点,请求)]
        return [自身._账号候选(端点)]

    def _未连接(自身,种类):
        '无模型路由插件连接时的默认部署'
        if 种类=='api-key':
            return {'baseURL':官方基址}
        条目=取启动环境(自身.ctx).取(部署环境变量)
        if 条目 is None or 条目['value'] is None or len(条目['value'])==0:
            return {'baseURL':官方基址}
        配置值=条目['value']
        try:
            解析=解析网址(配置值)
            含用户=(解析.username is not None and 解析.username!='') or (解析.password is not None and 解析.password!='')
            if 解析.scheme not in ('http','https') or 含用户:
                raise ValueError(f'{部署环境变量} 必须是不含凭证的 HTTP(S) URL')
        except Exception as 错误:
            raise 部署错误(错误)
        return {'baseURL':配置值}

    def _密钥候选(自身,连接,端点,请求):
        '在连接引用下读 API 密钥并写入请求头'
        引用=连接['reference'] if 'reference' in 连接 and 连接['reference'] is not None else 默认密钥引用
        所有者=连接['owner'] if 'owner' in 连接 and 连接['owner'] is not None else 请求['consumer']
        上下文=自身.ctx
        def 已配置():
            '不校验、不访问目的地，只问是否已配置'
            return 凭证引用已配置(上下文,引用)
        def 解析():
            '释放密钥授权；未配置则 None'
            原始=解析凭证引用(上下文,引用)
            if 原始 is None:
                return None
            检查=规范化密钥(原始)
            if not 检查['ok']:
                raise 凭证非法(不可用密钥说明(检查['reason'],所有者,引用))
            头表={}
            头名列表=请求['apiKeyHeaders'] if 'apiKeyHeaders' in 请求 and 请求['apiKeyHeaders'] is not None else ['authorization']
            for 头名 in 头名列表:
                头表[头名]=f'Bearer {检查["value"]}' if 头名=='authorization' else 检查['value']
            return 签发授权('api-key',端点,头表,引用).成字典()
        return 鉴权候选('api-key',端点,已配置,解析,引用)

    def _账号候选(自身,端点):
        '经账号服务签发端点凭证；未挂载账号服务则无凭证'
        上下文=自身.ctx
        def 已配置():
            '账号服务能否为该端点给出凭证'
            账号服务=上下文.get('deepseekAccount')
            if 账号服务 is None:
                return False
            return 账号服务.解析请求凭证(端点) is not None
        def 解析():
            '释放账号授权；未配置则 None'
            账号服务=上下文.get('deepseekAccount')
            if 账号服务 is None:
                return None
            凭证=账号服务.解析请求凭证(端点)
            if 凭证 is None:
                return None
            拒绝=_未写
            if 'reject' in 凭证 and 凭证['reject'] is not None:
                拒绝=凭证['reject']
            return 签发授权('account',端点,凭证['headers'],_未写,拒绝).成字典()
        return 鉴权候选('account',端点,已配置,解析)

default=deepseek鉴权
