from math import isfinite as 是有限#有限判定
__all__=['是否有限数','是否整值数','是否正有限数']#仅中文公开名

def 十六进制(数据:int|bytes|bytearray):
    if isinstance(数据, int):
        return hex(数据)
    elif isinstance(数据,bytes):
        return 数据.hex()
    elif isinstance(数据, bytearray):
        return 数据.hex()
    raise TypeError("数据类型错误")
def 是否有限数(值)->bool:
    '整数或浮点且有限，排除布尔'
    if isinstance(值,bool):#布尔是 int 的子类，必须先排除
        return False#布尔不是有限数
    if isinstance(值,int):#任意大小的 int 都有限
        return True#不交给 math.isfinite，避免超长整数转 double 溢出
    if isinstance(值,float):#浮点才需要判有限
        return 是有限(值)#nan 与 inf 为假
    return False#其余类型不是数字

def 是否整值数(值)->bool:
    '整数或数值为整数的浮点，排除布尔。整数用 int 自己的范围'
    if isinstance(值,bool):#布尔是 int 的子类，必须先排除
        return False#布尔不是整数
    if isinstance(值,int):#任意大小的 int 都是整数
        return True#是整数
    if isinstance(值,float):#浮点只看数值是否为整数
        return 值.is_integer()#整值即真
    return False#其余类型不是数字

def 是否正有限数(值)->bool:
    '大于零的有限整数或浮点，排除布尔'
    if 是否有限数(值):#先确认是有限数
        return 值>0#再要求为正
    return False#不是有限数
