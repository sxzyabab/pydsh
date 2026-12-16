'助手流记录与时间戳校验：安全整数、可逆间隙与游程键集'
import math#负零
from ....工具.值 import 快照json值#无损快照

__all__=()

安全整数上限=9007199254740991#Number.MAX_SAFE_INTEGER

def _是否安全整数(值):
    '值是否为 Number.isSafeInteger 意义上的安全整数'
    if isinstance(值,bool):#布尔不是整数
        return False
    if isinstance(值,int):
        return abs(值)<=安全整数上限
    if isinstance(值,float) and 值.is_integer():
        return abs(值)<=安全整数上限
    return False

def _是否负零(值):
    '是否为 IEEE 负零'
    return isinstance(值,float) and 值==0.0 and math.copysign(1.0,值)<0

def _安全时间(值):
    '校验助手流时间戳'
    if not _是否安全整数(值):
        raise TypeError('助手流时间必须是安全整数，实际为 '+str(值))
    return int(值)

def _安全下标(值,标签):
    '校验非负安全整数下标'
    if (not _是否安全整数(值)) or 值<0 or _是否负零(值):
        raise TypeError(标签+' 的 index 必须是非负安全整数')
    return int(值)

def _快照块(块):
    '''无损快照流块。
    三种高频增量只含标量字段，按精确键集与标量类型直接抄一份；其余块仍走 JSON
    '''
    if type(块) is dict:#只对普通 dict 走快路径
        下标=块.get('index')
        if type(下标) is int:
            类型=块.get('type')
            if 类型=='text-delta' or 类型=='reasoning-delta':
                if len(块)==3 and type(块.get('text')) is str:
                    return {'type':类型,'index':下标,'text':块['text']}
            elif 类型=='tool-call-delta':
                调用号=块.get('id')
                参数=块.get('argumentsDelta')
                名字=块.get('name')
                if (len(块)==5 and type(调用号) is str
                        and type(参数) is str):#无 name
                    return {'type':类型,'index':下标,'id':调用号,'argumentsDelta':参数}
                if (len(块)==6 and type(调用号) is str
                        and type(参数) is str and type(名字) is str):#带 name
                    return {'type':类型,'index':下标,'id':调用号,
                        'argumentsDelta':参数,'name':名字}
            elif 类型=='block-start':
                块类型=块.get('blockType')
                if len(块)==3 and type(块类型) is str:
                    return {'type':类型,'index':下标,'blockType':块类型}
    try:
        return 快照json值(块)
    except ValueError:
        raise TypeError('助手流分块必须能无损序列化为 JSON') from None

def _安全间隙(前,后):
    '可逆时间差；不可表示则 None'
    间隙=后-前
    if (not _是否安全整数(间隙)) or 前+间隙!=后:#差不能安全往返就不能并进游程
        return None
    return int(间隙)

def _精确键(记录,键列表,标签):
    '记录键集必须恰好等于给定键列表'
    if len(记录)!=len(键列表) or any(字段名 not in 记录 for 字段名 in 键列表):
        raise TypeError(标签+' 助手流记录必须恰好包含 '+', '.join(键列表))

def _字符串数组(值,标签):
    '校验字符串数组'
    if not isinstance(值,list) or any(not isinstance(成员,str) for 成员 in 值):
        raise TypeError(标签+' 必须是字符串数组')
    return 值

def _校验游程(记录,成员数,标签):
    '校验打包游程的时间与下标'
    _安全时间(记录['time0'])
    _安全下标(记录['index'],标签)
    时间差=记录['dt']
    if not isinstance(时间差,list) or any(not _是否安全整数(值) for 值 in 时间差):
        raise TypeError(标签+' 的 dt 必须只含安全整数')
    if len(时间差)!=成员数-1:
        raise TypeError(标签+' 的 dt 长度必须比成员少 1')
    时间=记录['time0']
    for 间隙 in 时间差:
        时间=时间+间隙
        if not _是否安全整数(时间):
            raise TypeError(标签+' 的成员时间必须保持为安全整数')

def _校验记录(值):
    '校验一条助手流记录'
    if not isinstance(值,dict):
        raise TypeError('助手流记录必须是对象')
    类型=值.get('type')
    #文本和推理游程键集固定，文本不得为空
    if 类型=='text-chunks' or 类型=='reasoning-chunks':
        _精确键(值,['type','time0','index','dt','texts'],类型)
        文本=_字符串数组(值['texts'],类型+' texts')
        if len(文本)==0:
            raise TypeError(类型+' 的文本不得为空')
        _校验游程(值,len(文本),类型)
        return 值
    #工具调用游程有 name 时多一个键
    if 类型=='tool-call-chunks':
        if 'name' in 值:
            键列表=['type','time0','index','dt','id','name','args']
        else:
            键列表=['type','time0','index','dt','id','args']
        _精确键(值,键列表,类型)
        参数=_字符串数组(值['args'],'tool-call-chunks args')
        if len(参数)==0:
            raise TypeError('tool-call-chunks 的 args 不得为空')
        if not isinstance(值.get('id'),str) or len(值['id'])==0:
            raise TypeError('tool-call-chunks 的 id 必须是非空字符串')
        if 'name' in 值 and (not isinstance(值['name'],str) or len(值['name'])==0):
            raise TypeError('tool-call-chunks 的 name 必须是非空字符串')
        _校验游程(值,len(参数),类型)
        return 值
    #原始块单独校验时间，再做无损快照
    if 类型=='chunk':
        _精确键(值,['type','time','chunk'],'chunk')
        时间=_安全时间(值['time'])
        块值=值['chunk']
        if not isinstance(块值,dict):
            raise TypeError('助手流原始分块必须是无损 JSON 对象')
        try:
            块=_快照块(块值)
        except TypeError as 错误:
            raise TypeError('助手流原始分块必须是无损 JSON 对象') from 错误
        return {'type':'chunk','time':时间,'chunk':块}
    raise TypeError('不支持的助手流记录 '+repr(类型))
