'溢出须知的固定拼写，以及从持久文本里认出它'
import re
from ...工具.输出保留 import 描述省略
from ...基础设施.通用工具 import 最大安全整数

左括号='('
右括号=')'
定位=' Full formatted result stored at: '
指引分隔='. '
分隔='\n\n'
精确省略=描述省略({'kind':'exact','count':0},'bytes')
计数偏移=精确省略.find('0')
计数后缀=精确省略[计数偏移+1:]

def 格式化溢出须知(省略:dict,引用,图像数:int=0)->str:
    '拼到持留预览后面的须知，用词和存下去的文本一致'
    图像句=(' Omitted '+str(图像数)+' images.') if 图像数>0 else ''
    return 左括号+描述省略(省略,'bytes')+图像句+定位+str(引用.定位器)+指引分隔+str(引用.检索提示)+右括号

def 含溢出须知(文本:str)->bool:
    '持久文本末尾是否有一条完整的溢出须知'
    if not 文本.endswith(右括号):
        return False
    起点=0
    while True:
        下一段=文本.find(分隔+左括号,起点)
        候选=文本[起点:(-len(右括号) if 下一段<0 else 下一段)]
        定位处=候选.find(定位,len(左括号))
        if 候选.startswith(左括号) and 定位处>=0 and 是省略句(候选[len(左括号):定位处]):
            return 文本.find(指引分隔,起点+定位处+len(定位))>=0
        if 下一段<0:
            return False
        起点=下一段+len(分隔)

def 是省略句(文本:str)->bool:
    '这段是不是描述省略写出来的句子'
    图像须知=re.search(r' Omitted ([1-9][0-9]*) images\.$',文本)
    if 图像须知 is not None:
        数字=int(图像须知.group(1))
        if 数字>最大安全整数:
            return False
        文本=文本[:图像须知.start()]
    if 文本==描述省略({'kind':'none'},'bytes') or 文本==描述省略({'kind':'unknown'},'bytes'):
        return True
    计数文本=文本[计数偏移:len(文本)-len(计数后缀)]
    try:
        计数=int(计数文本)
    except ValueError:
        return False
    return 计数>=0 and 计数<=最大安全整数 and 文本==描述省略({'kind':'exact','count':计数},'bytes')

__all__=['格式化溢出须知','含溢出须知']
