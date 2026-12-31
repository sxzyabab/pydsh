# Pydsh - 更易用的dsh

## 声明

**此仓库非官方仓库**（ 官方仓库: [https://github.com/deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) ）

此仓库为官方deepseek harness的python版，大部分代码由**AI翻译**，并由**人工润色**

为了便于研究，该仓库采用全中文设计，**部分内容有删改**，需要原文请至官方仓库寻找

## 赞助指南 - deepseek
迁移的TOKEN成本巨大,个人有些负担不起
如果愿意赞助我一些,感激不尽
Tracking ID:`00dbba96-ec3f-4c2f-ae2d-3e8780fb5c0b`
许愿一个用不完的API KEY

## 安装

从 [Pypi](https://pypi.org/project/pydsh/) 安装:
(注:**大部分功能目前无法正常运行**,不过至少还有个残疾版TUI)
```
pip install pydsh
```

从源码安装:
```shell
git clone https://github.com/sxzyabab/pydsh.git
cd pydsh
#直接安装到python的包文件夹
pip install .
#或者使用开发安装,`git pull`后立即生效
pip install -e .
```

或下载源码后直接导入(使用`importlib`或改名为不含`-`的名称后导入)

使用TUI:
```
pydsh tui
```

## 与官方dsh开发哲学上的区别
* 面向人类优化，重点优化**可读性**，**可审查性**，开发效率
* 更高的权限限制
* 更高的自定义自由度
* 更高效的协议

## 文件导览
[基准测试](基准测试/) #原benchmark/ ,暂未加入

[示例](示例/) #暂未加入

[开发工具](开发工具/) #开发用便捷脚本

[文档](文档/)/
    [.agents](文档/.agents/) #原.agents/
    [官方文档](文档/官方文档/) #原doc/

[源码](源码)/ #原packages/

注:部分外围内容(官方开发用脚本等非核心代码)不加入