'定位 LibreOffice Kit。本进程没有 Node 的 Kit 包，查找结果是缺失'
from .异常 import 套件错误
__all__=['解析套件模块']

def 解析套件模块():
    '没有可导入的 Kit 入口。下一次调用会再查，不把这次缺失缓存成永久失败'
    return {'种类':'缺失','错误':套件错误('未安装 LibreOffice Kit。')}
