'翻译请求用的码元计数和易失配置读取'

__all__=['码元数','读取易失']

def 码元数(文本):
    '按 UTF-16 码元计长度，一个辅助平面字符算两个'
    return len(文本.encode('utf-16-le'))//2

def 读取易失(字段):
    '字典、列表和字符串本身就是值；只有其余对象的 get 才是易失读取'
    if isinstance(字段,(dict,list,str,bytes,bytearray)):
        return 字段
    取值=getattr(字段,'get',None)
    if callable(取值):
        return 取值()
    return 字段
