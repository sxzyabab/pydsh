'模组调用入参、抛出文案、JSON 与冻结'
import copy,json
__all__=['消息','记录','要求字符串','编码json','深冻结值','浅冻结副本','是有限数','是结果对象']

def 消息(错误):
    '抛出值的给人看的文本：异常用它的消息，其余转成文本'
    if isinstance(错误,BaseException) and len(错误.args)>0:
        return str(错误.args[0])
    return str(错误)

def 记录(输入):
    '模组调用入参当字段记录；不是对象就当空记录。列表不是字段记录'
    if isinstance(输入,dict):
        return 输入
    return {}

def 要求字符串(文本,字段说明):
    '要求一个字符串字段'
    if not isinstance(文本,str):
        raise TypeError(字段说明+'必须是字符串')
    return 文本

def 编码json(待编码):
    '按 JSON.stringify 能带走的值编码；带不走则 None'
    try:
        return json.dumps(待编码,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    except (TypeError,ValueError):#函数、环、非有限数
        return None

def 是有限数(数字):
    '有限的数，布尔不算'
    if isinstance(数字,bool) or not isinstance(数字,(int,float)):
        return False
    return 数字==数字 and 数字 not in (float('inf'),float('-inf'))

def 浅冻结副本(原值):
    '浅拷贝一份映射。函数等值原样留在副本里'
    if not isinstance(原值,dict):
        return 原值
    return dict(原值)

def 深冻结值(原值):
    '按层复制事件入参。deepcopy 保留环，函数当叶子'
    return copy.deepcopy(原值)

def 是结果对象(结果):
    '钩子结果必须是对象。None 对应 null，算一份答案；字符串和数字不算'
    if 结果 is None:
        return True
    if isinstance(结果,(str,bytes,bool)) or type(结果) in (int,float):
        return False
    if callable(结果) and not isinstance(结果,(dict,list)):
        return False
    return True
