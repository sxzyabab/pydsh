'线上 base64 上传准入'
from ...基础设施.通用工具 import 严格解码base64
from .异常 import 附件错误,图像准入错误
from .类型 import 保存图像附件,保存文件附件
__all__=['准入编码图像批次','准入编码文件']

def _解码base64(数据,是否图像,接受空):
    '空文件可以是零字节。图像的空串和其他非规范写法都拒绝'
    if 数据=='' and 接受空:
        return b''
    try:
        return 严格解码base64(数据)
    except (ValueError,TypeError) as 错误:
        if 是否图像:
            raise 图像准入错误('图像上传不是规范的 base64') from 错误
        raise 附件错误('文件上传不是规范的 base64') from 错误

def 准入编码图像批次(附件存储,图像列表):
    '每条先解成字节，再交给存储做批次上限和提交'
    输入列表=[]
    for 图像 in 图像列表:
        名称=图像['name'] if 'name' in 图像 else None
        输入列表.append(保存图像附件(_解码base64(图像['data'],True,False),图像['mediaType'],名称))
    return 附件存储.保存图像批次(输入列表)

def 准入编码文件(附件存储,文件):
    '空文件按零字节提交。名称缺席就不传'
    数据=_解码base64(文件['data'],False,True)
    名称=文件['name'] if 'name' in 文件 else None
    return 附件存储.保存文件(保存文件附件(数据,名称))
