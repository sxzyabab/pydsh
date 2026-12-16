'目录选择缝的浏览一层长什么样。只有结构，没有运行时'
from typing import TypedDict as 类型字典

__all__=['目录项','目录列表']


class 目录项(类型字典):
    '浏览器的一行'
    name:str#根屑带完整路径
    path:str#宿主绝对路径，客户端不拼接
    hidden:bool#POSIX 上点开头算隐藏


class 目录列表(类型字典):
    '一层及其祖先'
    path:str#被列目录的绝对路径
    home:str#面包屑 Home 落在这里
    crumbs:list#每屑可跳，hidden 恒为假
    entries:list#按名排序，含目录符号链接
    truncated:bool#尾部被截，隐藏行计入上限
