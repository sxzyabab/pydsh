import base64,hashlib,json
__all__=[
    '紧凑json编码','字节转base64url','base64url转字节','严格解码base64',
    '摘要十六进制','构造dataurl',
]#仅中文公开名

def 紧凑json编码(值,排序键:bool=False)->str:
    '编码为无空白、保留非ASCII、拒绝NaN与无穷的JSON文本；排序键为真时键按字典序输出，便于比较与取指纹'
    return json.dumps(值,ensure_ascii=False,separators=(',',':'),allow_nan=False,sort_keys=排序键)#紧凑编码

def 字节转base64url(数据:bytes)->str:
    '字节编码为不带填充等号的base64url文本'
    return base64.urlsafe_b64encode(数据).decode('ascii').rstrip('=')#URL安全字母表并去掉填充

def base64url转字节(文本:str)->bytes:
    '解码不带填充等号的base64url文本'
    填充个数=(4-len(文本)%4)%4#补齐到4的倍数所需的等号个数
    return base64.urlsafe_b64decode(文本+'='*填充个数)#补回填充后解码

def 构造dataurl(媒体类型:str,数据:bytes)->str:
    '构造 data:媒体类型;base64,载荷 形式的 data URL'
    return f"data:{媒体类型};base64,{base64.b64encode(数据).decode('ascii')}"#标准base64载荷

def 严格解码base64(文本:str)->bytes:
    '只接受规范的标准base64：字符集合法、填充正确、非空；否则抛ValueError'
    字节=base64.b64decode(文本,validate=True)#严格校验字符集，非法字符直接抛错
    if len(文本)==0 or base64.b64encode(字节).decode('ascii')!=文本:#空串，或再编码与原文不一致
        raise ValueError('不是规范的base64文本')#拒绝非规范写法
    return 字节#返回解码后的字节

def 摘要十六进制(数据:str|bytes,算法名:str='sha256')->str:
    '计算摘要并以小写十六进制返回；文本先按UTF-8转字节；算法名取hashlib支持的名称'
    if isinstance(数据,str):#文本需要先转为字节
        数据=数据.encode('utf-8')#按UTF-8编码
    return hashlib.new(算法名,数据).hexdigest()#按指定算法计算摘要
