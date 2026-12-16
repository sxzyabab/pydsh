from math import isfinite as 是有限,copysign as 复制符号#有限判定与负零符号
__all__=['最大安全整数','是否有限数','是否整值数','是否正有限数','是否正安全整数','是否非负安全整数','是否有限json数字']#仅中文公开名

最大安全整数=2**53-1#外来 JSON 整数往返上限。是否正安全整数、是否非负安全整数、是否有限json数字用它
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

def 是否正安全整数(值)->bool:
    '外来 JSON 的正整数。排除布尔，并且不超过双精度可往返的范围'
    if 是否整值数(值):#先确认是整值数
        return 0<值<=最大安全整数#正且不越界
    return False#不是整值数

def 是否非负安全整数(值)->bool:
    '外来 JSON 的非负整数。排除布尔，并且不超过双精度可往返的范围'
    if 是否整值数(值):#先确认是整值数
        return 0<=值<=最大安全整数#非负且不越界
    return False#不是整值数

def 是否有限json数字(值)->bool:
    '只用于外来 JSON。有限、不是负零；整数对象还须落在双精度可往返的范围内。排除布尔'
    if not 是否有限数(值):#不是有限数
        return False#不能当外来 JSON 数字
    if isinstance(值,float) and 值==0.0 and 复制符号(1.0,值)<0:#负零往返会丢符号
        return False#负零不合格
    if isinstance(值,int):#外来 JSON 的整数不能超出双精度可往返范围
        return abs(值)<=最大安全整数#越界即假
    return True#有限浮点可写
