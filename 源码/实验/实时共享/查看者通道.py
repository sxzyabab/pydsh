'查看者经中继交给所有者的读取。中继只搬运编码后的值'
from ...基础设施.通用工具 import 最大安全整数,是否有限json数字
from ..liveshare协议 import 查看者全局名
__all__=['查看者全局名','只读拒绝码','构造只读拒绝回答','解析查看者请求','获取查看者请求目标']

只读拒绝码='liveshare/read-only'

def 是记录(候选):
    '普通对象。数组不是'
    return isinstance(候选,dict)

def 解析流标识(候选):
    '正的安全整数'
    if isinstance(候选,bool) or not isinstance(候选,(int,float)):
        return None
    if isinstance(候选,float) and not 候选.is_integer():
        return None
    if not 是否有限json数字(候选):
        return None
    整数=int(候选)
    if 整数<=0 or 整数>最大安全整数:
        return None
    return 整数

def 构造只读拒绝回答(端点):
    '读者处理器自己拒绝时的 403'
    return {
        'status':403,
        'body':{
            'ok':False,
            'error':{
                'code':只读拒绝码,
                'message':'liveshare：不能通过分享读取 '+端点,
                'details':{},
            },
        },
    }

def 解析查看者请求(候选):
    '不是这四种请求就没有'
    if not 是记录(候选):
        return None
    操作=候选.get('op')
    if 操作=='call':
        if isinstance(候选.get('path'),str) and 候选['path'].startswith('/') and 'body' in 候选 and 候选['body'] is not None:
            return {'op':'call','path':候选['path'],'body':候选['body']}
        return None
    if 操作=='stream-open':
        标识=解析流标识(候选.get('id'))
        if 标识 is None or not isinstance(候选.get('endpoint'),str) or 候选['endpoint']=='' or 'payload' not in 候选:
            return None
        return {'op':'stream-open','id':标识,'endpoint':候选['endpoint'],'payload':候选['payload']}
    if 操作=='stream-next':
        标识=解析流标识(候选.get('id'))
        if 标识 is None:
            return None
        return {'op':'stream-next','id':标识}
    if 操作=='asset':
        if isinstance(候选.get('path'),str):
            return {'op':'asset','path':候选['path']}
        return None
    return None

def 获取查看者请求目标(信封):
    '一元信封的 payload，或流载荷里的 args.request'
    if not 是记录(信封):
        return None
    载荷=信封['payload'] if 是记录(信封.get('payload')) else 信封
    参数=载荷['args'] if 是记录(载荷.get('args')) else None
    if 参数 is not None and 是记录(参数.get('request')):
        return 参数['request']
    return 载荷
