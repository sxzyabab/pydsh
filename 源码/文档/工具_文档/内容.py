'Office 工具结果交给模型时的文本和图像块'
from __future__ import annotations
__all__=['渲染图片内容','渲染文件内容']

def 字体行(缺失字体:list)->str:
    '没有缺失字体就不加这一句'
    if len(缺失字体)==0:
        return ''
    return '\n未安装并已替换的字体：'+', '.join(缺失字体)+'。'

def 位置(图像:dict)->str:
    '页、工作表或区域'
    if 'page' in 图像 and 图像['page'] is not None:
        return '第 '+str(图像['page'])+' 页'
    if 'sheet' not in 图像 or 图像['sheet'] is None:
        return '图片'
    if 'range' not in 图像 or 图像['range'] is None:
        return '工作表 "'+图像['sheet']+'"'
    return '工作表 "'+图像['sheet']+'" '+图像['range']

def 渲染图片内容(值:dict)->list:
    '先总述，再每张图一个说明和一个图像块'
    数量=len(值['images'])
    块=[{
        'type':'text',
        'text':'已渲染 '+值['path']+' 的 '+str(数量)+' 张图片（文档共 '+str(值['pageCount'])+' 张），分辨率 '+str(值['dpi'])+' DPI。'+字体行(值['missingFonts']),
    }]
    for 图像 in 值['images']:
        块.append({'type':'text','text':位置(图像)+': '+str(图像['width'])+'x'+str(图像['height'])+' px'})
        附件={
            'attachmentId':图像['attachmentId'],
            'mediaType':图像['mediaType'],
            'bytes':图像['bytes'],
            'width':图像['width'],
            'height':图像['height'],
        }
        if 图像.get('originalDimensions') is not None:
            附件['originalDimensions']=dict(图像['originalDimensions'])
        块.append({'type':'image','attachment':附件})
    return 块

def 渲染文件内容(值:dict)->list:
    '告诉模型临时文件在哪，并要求马上复制走'
    动词='已转换' if 值['operation']=='convert' else '已重算'
    if 'pageCount' not in 值 or 值['pageCount'] is None:
        页=''
    else:
        页='，'+str(值['pageCount'])+' 页'
    return [{'type':'text','text':动词+' '+值['path']+' 为 '+值['format']+'（'+str(值['bytes'])+' 字节'+页+'）：'+值['file']+'\n'
        +'请立刻用 shell 把这个临时文件复制到目标位置；保留期过后或为腾出空间时它可能被删除，本对话结束时也会删除。'+字体行(值['missingFonts'])}]
