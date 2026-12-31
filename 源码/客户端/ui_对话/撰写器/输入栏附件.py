'撰写器的附件纳入：整批检查图片限额，拒绝时写成栏内通知'
from __future__ import annotations
lazy from ..服务 import 会话控制器

__all__=['输入栏附件']


class 输入栏附件:
    def 纳入(自身,文件列:list,目录:set|None):
        '整批检查图片限额。拒绝就写通知，不进轨'
        属性=自身.属性
        if 属性.get('addFiles') is None or len(文件列)==0:
            return
        if 目录 is None:
            目录=set()
        投影=属性.get('投影')
        限额=投影.面('imageLimits').取快照() if 投影 is not None else None
        会话源=属性.get('会话')
        会话=None if 会话源 is None else 会话源.读快照()
        子=None
        if 会话 != None:
            子=会话.子智能体
        可继续=isinstance(子,dict) and 子.get('address',{}).get('mode')=='continuable'
        if 可继续 and any((文件 in 目录) or (not 会话控制器.是图片媒体类型(getattr(文件,'type',''))) for 文件 in 文件列):
            自身.写通知('仅支持 PNG、JPG、WebP、GIF 格式的图片')
            return
        if 限额 is not None:
            类型=限额.get('mediaTypes') or []
            图片=[文件 for 文件 in 文件列 if getattr(文件,'type','') in 类型]
            if len(图片)>限额.get('maxImagesPerMessage',0):
                上限=限额.get('maxImagesPerMessage')
                自身.写通知('一条消息最多添加 '+('' if 上限 is None else str(上限))+' 张图片')
                return
        拒绝=属性['addFiles'](文件列,目录)
        if 拒绝 is not None:
            自身.写通知(拒绝)

    def 写通知(自身,通知文本:str):
        '走输入壳的通知通道。没有输入壳时这条拒绝就只剩这一句'
        壳=自身.属性.get('输入壳')
        if 壳 is not None:
            壳.notify('error',通知文本)
