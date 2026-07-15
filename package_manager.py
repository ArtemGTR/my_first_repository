#!/usr/bin/env python3
"""
🎯 PIP Package Manager with GUI
Полноценный инструмент для управления Python-пакетами:
- Просмотр установленных пакетов (pipdeptree)
- Просмотр зависимостей пакетов в виде дерева
- Удаление пакетов и их зависимостей
"""

import subprocess
import sys
import json
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from typing import List, Dict, Optional
import threading


class PackageNode:
    """Узел дерева зависимостей"""
    def __init__(self, name: str, version: str, dependencies: List['PackageNode'] = None):
        self.name = name
        self.version = version
        self.dependencies = dependencies or []
    
    def __repr__(self):
        return f"{self.name}=={self.version}"


class PipPackageManager:
    """Класс для работы с pip и pipdeptree"""
    
    @staticmethod
    def run_command(args: List[str]) -> tuple[bool, str]:
        """Выполняет команду и возвращает результат"""
        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=300
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "⏱️ Тайм-аут выполнения команды"
        except Exception as e:
            return False, f"❌ Ошибка: {str(e)}"
    
    @staticmethod
    def check_pipdeptree() -> bool:
        """Проверяет наличие pipdeptree"""
        success, _ = PipPackageManager.run_command([
            sys.executable, '-m', 'pip', 'show', 'pipdeptree'
        ])
        return success
    
    @staticmethod
    def install_pipdeptree() -> tuple[bool, str]:
        """Устанавливает pipdeptree"""
        return PipPackageManager.run_command([
            sys.executable, '-m', 'pip', 'install', 'pipdeptree'
        ])
    
    @staticmethod
    def get_package_tree() -> tuple[bool, str]:
        """Получает дерево пакетов через pipdeptree (JSON)"""
        return PipPackageManager.run_command([
            sys.executable, '-m', 'pipdeptree', '--json-tree'
        ])
    
    @staticmethod
    def get_reverse_tree() -> tuple[bool, str]:
        """Получает обратное дерево зависимостей"""
        return PipPackageManager.run_command([
            sys.executable, '-m', 'pipdeptree', '--json-tree', '--reverse'
        ])
    
    @staticmethod
    def get_installed_packages() -> List[tuple]:
        """Получает список установленных пакетов"""
        success, output = PipPackageManager.run_command([
            sys.executable, '-m', 'pip', 'list', '--format=freeze'
        ])
        if not success:
            return []
        
        packages = []
        for line in output.strip().split('\n'):
            if '==' in line:
                name, version = line.split('==')
                packages.append((name.strip(), version.strip()))
        
        return sorted(packages, key=lambda x: x[0].lower())
    
    @staticmethod
    def get_package_info(package_name: str) -> tuple[bool, str]:
        """Получает информацию о пакете"""
        return PipPackageManager.run_command([
            sys.executable, '-m', 'pip', 'show', package_name
        ])
    
    @staticmethod
    def uninstall_package(package_name: str) -> tuple[bool, str]:
        """Удаляет указанный пакет"""
        return PipPackageManager.run_command([
            sys.executable, '-m', 'pip', 'uninstall', '-y', package_name
        ])


def parse_deptree_json(json_str: str) -> List[Dict]:
    """Парсит JSON вывод pipdeptree"""
    try:
        data = json.loads(json_str)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return []


def build_dependency_tree(packages_json: List[Dict], package_name: str = None) -> Optional[Dict]:
    """Находит пакет в дереве и возвращает его с зависимостями"""
    def find_package(packages: List[Dict], name: str) -> Optional[Dict]:
        for pkg in packages:
            if pkg.get('package_name', '').lower() == name.lower():
                return pkg
            # Рекурсивный поиск во вложенных зависимостях
            if 'dependencies' in pkg:
                found = find_package(pkg['dependencies'], name)
                if found:
                    return found
        return None
    
    return find_package(packages_json, package_name) if package_name else None


def format_tree(tree: Dict, indent: int = 0, lines: List[str] = None) -> str:
    """Форматирует дерево зависимостей для отображения"""
    if lines is None:
        lines = []
    
    prefix = "  " * indent
    icon = "📦" if indent == 0 else "├─" if tree.get('dependencies') else "└─"
    
    pkg_name = tree.get('package_name', 'unknown')
    pkg_version = tree.get('installed_version', '?')
    lines.append(f"{prefix}{icon} {pkg_name}=={pkg_version}")
    
    deps = tree.get('dependencies', [])
    for i, dep in enumerate(deps):
        is_last = i == len(deps) - 1
        dep_prefix = prefix.replace("├─", "│ ").replace("└─", "  ")
        sub_prefix = "└─" if is_last else "├─"
        
        dep_name = dep.get('package_name', 'unknown')
        dep_version = dep.get('installed_version', '?')
        lines.append(f"{dep_prefix}{sub_prefix} {dep_name}=={dep_version}")
        
        # Вложенные зависимости
        if dep.get('dependencies'):
            sub_indent = indent + 1 if is_last else indent + 1
            sub_prefix_str = "  " if is_last else "│ "
            for j, sub_dep in enumerate(dep['dependencies']):
                sub_is_last = j == len(dep['dependencies']) - 1
                sub_sub_prefix = "└─" if sub_is_last else "├─"
                sub_dep_name = sub_dep.get('package_name', 'unknown')
                sub_dep_version = sub_dep.get('installed_version', '?')
                lines.append(f"{sub_prefix_str}  {sub_sub_prefix} {sub_dep_name}=={sub_dep_version}")
    
    return '\n'.join(lines)


class PackageManagerGUI:
    """Основной класс GUI-приложения"""
    
    COLORS = {
        'bg_primary': '#1a1a2e',
        'bg_secondary': '#16213e',
        'bg_tertiary': '#0f3460',
        'accent': '#e94560',
        'accent_hover': '#ff6b6b',
        'text_primary': '#ffffff',
        'text_secondary': '#a0a0a0',
        'success': '#00d26a',
        'warning': '#ffc107',
        'danger': '#dc3545',
        'info': '#17a2b8'
    }
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("📦 PIP Package Manager (pipdeptree)")
        self.root.geometry("1200x800")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.COLORS['bg_primary'])
        
        self.pip_manager = PipPackageManager()
        self.packages: List[tuple] = []
        self.filtered_packages: List[tuple] = []
        self.selected_package: Optional[tuple] = None
        self.deptree_data: List[Dict] = []
        self.reverse_deptree_data: List[Dict] = []
        self.pipdeptree_available = False
        
        self.setup_styles()
        self.check_dependencies()
        self.create_widgets()
        self.load_packages()
        
        # Центрирование окна
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def check_dependencies(self):
        """Проверяет наличие pipdeptree"""
        self.pipdeptree_available = self.pip_manager.check_pipdeptree()
        
        if not self.pipdeptree_available:
            response = messagebox.askyesno(
                "pipdeptree не найден",
                "Для полноценной работы требуется pipdeptree.\n"
                "Хотите установить его сейчас?"
            )
            if response:
                self.set_status("⏳ Установка pipdeptree...")
                success, output = self.pip_manager.install_pipdeptree()
                if success:
                    self.pipdeptree_available = True
                    messagebox.showinfo("Успех", "✅ pipdeptree установлен!")
                    self.set_status("✅ pipdeptree установлен")
                else:
                    messagebox.showerror("Ошибка", f"Не удалось установить pipdeptree:\n{output}")
                    self.set_status("❌ Ошибка установки pipdeptree")
            else:
                self.set_status("⚠️ pipdeptree не установлен - базовый режим")
    
    def setup_styles(self):
        """Настройка стилей ttk"""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure("Custom.Treeview",
            background=self.COLORS['bg_secondary'],
            foreground=self.COLORS['text_primary'],
            fieldbackground=self.COLORS['bg_secondary'],
            rowheight=30,
            font=('Segoe UI', 10)
        )
        style.configure("Custom.Treeview.Heading",
            background=self.COLORS['bg_tertiary'],
            foreground=self.COLORS['text_primary'],
            font=('Segoe UI', 10, 'bold')
        )
        style.map("Custom.Treeview",
            background=[('selected', self.COLORS['accent'])],
            foreground=[('selected', self.COLORS['text_primary'])]
        )
        
        style.configure("Secondary.TButton",
            background=self.COLORS['bg_tertiary'],
            foreground=self.COLORS['text_primary'],
            font=('Segoe UI', 10),
            padding=(15, 8)
        )
        style.map("Secondary.TButton",
            background=[('active', self.COLORS['accent'])]
        )
        
        style.configure("Danger.TButton",
            background=self.COLORS['danger'],
            foreground=self.COLORS['text_primary'],
            font=('Segoe UI', 10, 'bold'),
            padding=(15, 8)
        )
        style.map("Danger.TButton",
            background=[('active', '#ff4757')]
        )
        
        style.configure("Success.TButton",
            background=self.COLORS['success'],
            foreground=self.COLORS['text_primary'],
            font=('Segoe UI', 10, 'bold'),
            padding=(15, 8)
        )
        style.map("Success.TButton",
            background=[('active', '#00e676')]
        )
    
    def create_widgets(self):
        """Создание виджетов интерфейса"""
        # === Header ===
        header_frame = tk.Frame(self.root, bg=self.COLORS['bg_primary'], pady=10)
        header_frame.pack(fill=tk.X, padx=20)
        
        title_label = tk.Label(
            header_frame,
            text="📦  PIP Package Manager",
            font=('Segoe UI', 24, 'bold'),
            fg=self.COLORS['text_primary'],
            bg=self.COLORS['bg_primary']
        )
        title_label.pack(side=tk.LEFT)
        
        self.deptree_badge = tk.Label(
            header_frame,
            text="🔧 pipdeptree",
            font=('Segoe UI', 10),
            bg=self.COLORS['success'] if self.pipdeptree_available else self.COLORS['warning'],
            fg=self.COLORS['bg_primary'],
            padx=10,
            pady=5
        )
        self.deptree_badge.pack(side=tk.RIGHT, padx=(0, 10))
        
        self.refresh_btn = tk.Button(
            header_frame,
            text="🔄  Обновить",
            font=('Segoe UI', 10),
            bg=self.COLORS['bg_tertiary'],
            fg=self.COLORS['text_primary'],
            activebackground=self.COLORS['accent'],
            activeforeground=self.COLORS['text_primary'],
            padx=20,
            pady=10,
            cursor='hand2',
            command=self.load_packages
        )
        self.refresh_btn.pack(side=tk.RIGHT)
        
        # === Main Content ===
        main_frame = tk.Frame(self.root, bg=self.COLORS['bg_primary'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        # === Left Panel - Package List ===
        left_frame = tk.Frame(main_frame, bg=self.COLORS['bg_secondary'], bd=2, relief=tk.RIDGE)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Search
        search_frame = tk.Frame(left_frame, bg=self.COLORS['bg_tertiary'], padx=10, pady=10)
        search_frame.pack(fill=tk.X)
        
        tk.Label(
            search_frame,
            text="🔍",
            font=('Segoe UI', 14),
            bg=self.COLORS['bg_tertiary'],
            fg=self.COLORS['text_primary']
        ).pack(side=tk.LEFT)
        
        self.search_entry = tk.Entry(
            search_frame,
            font=('Segoe UI', 12),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_primary'],
            insertbackground=self.COLORS['text_primary'],
            relief=tk.FLAT,
            bd=5
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        self.search_entry.bind('<KeyRelease>', self.on_search)
        
        # Package count
        self.count_label = tk.Label(
            left_frame,
            text="Пакетов: 0",
            font=('Segoe UI', 10),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_secondary'],
            anchor=tk.W,
            padx=10,
            pady=5
        )
        self.count_label.pack(fill=tk.X)
        
        # Treeview
        tree_frame = tk.Frame(left_frame, bg=self.COLORS['bg_secondary'])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        scrollbar_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.tree = ttk.Treeview(
            tree_frame,
            columns=('name', 'version'),
            show='headings',
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set,
            style='Custom.Treeview'
        )
        
        self.tree.heading('name', text='📦 Пакет', command=lambda: self.sort_tree('name'))
        self.tree.heading('version', text='📌 Версия', command=lambda: self.sort_tree('version'))
        self.tree.column('name', width=300, anchor=tk.W)
        self.tree.column('version', width=150, anchor=tk.CENTER)
        
        scrollbar_y.config(command=self.tree.yview)
        scrollbar_x.config(command=self.tree.xview)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_package_select)
        self.tree.bind('<Double-Button-1>', lambda e: self.show_dependency_tree())
        
        # === Right Panel - Package Info ===
        right_frame = tk.Frame(main_frame, bg=self.COLORS['bg_secondary'], bd=2, relief=tk.RIDGE)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0))
        
        # Info header
        info_header = tk.Frame(right_frame, bg=self.COLORS['bg_tertiary'], padx=15, pady=15)
        info_header.pack(fill=tk.X)
        
        self.info_title = tk.Label(
            info_header,
            text="🌳 Дерево зависимостей",
            font=('Segoe UI', 14, 'bold'),
            bg=self.COLORS['bg_tertiary'],
            fg=self.COLORS['text_primary']
        )
        self.info_title.pack(anchor=tk.W)
        
        # Mode selector
        mode_frame = tk.Frame(right_frame, bg=self.COLORS['bg_secondary'])
        mode_frame.pack(fill=tk.X, padx=15, pady=(10, 0))
        
        self.mode_var = tk.StringVar(value="deps")
        
        tk.Radiobutton(
            mode_frame,
            text="📥 Зависимости",
            variable=self.mode_var,
            value="deps",
            font=('Segoe UI', 10),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_primary'],
            selectcolor=self.COLORS['bg_tertiary'],
            activebackground=self.COLORS['bg_secondary'],
            command=self.on_mode_change
        ).pack(side=tk.LEFT, padx=(0, 15))
        
        tk.Radiobutton(
            mode_frame,
            text="📤 Зависят от этого",
            variable=self.mode_var,
            value="reverse",
            font=('Segoe UI', 10),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_primary'],
            selectcolor=self.COLORS['bg_tertiary'],
            activebackground=self.COLORS['bg_secondary'],
            command=self.on_mode_change
        ).pack(side=tk.LEFT)
        
        # Package details
        self.details_frame = tk.Frame(right_frame, bg=self.COLORS['bg_secondary'])
        self.details_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # Selected package name
        self.selected_name_label = tk.Label(
            self.details_frame,
            text="Выберите пакет из списка",
            font=('Segoe UI', 16, 'bold'),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_secondary']
        )
        self.selected_name_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Dependency tree view
        tree_container = tk.Frame(self.details_frame, bg=self.COLORS['bg_primary'])
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        self.deptree_text = scrolledtext.ScrolledText(
            tree_container,
            font=('Consolas', 10),
            bg=self.COLORS['bg_primary'],
            fg=self.COLORS['text_primary'],
            insertbackground=self.COLORS['text_primary'],
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.deptree_text.pack(fill=tk.BOTH, expand=True)
        self.deptree_text.insert('1.0', 'Выберите пакет для просмотра дерева зависимостей\n\n'
                                      '📥 Левый режим: пакеты, от которых зависит выбранный\n'
                                      '📤 Правый режим: пакеты, зависящие от выбранного')
        self.deptree_text.config(state='disabled')
        
        # Action buttons
        actions_frame = tk.Frame(right_frame, bg=self.COLORS['bg_tertiary'], padx=15, pady=15)
        actions_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.tree_btn = ttk.Button(
            actions_frame,
            text="🌳 Показать дерево",
            style="Secondary.TButton",
            command=self.show_dependency_tree
        )
        self.tree_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.info_btn = ttk.Button(
            actions_frame,
            text="ℹ️ Полная информация",
            style="Secondary.TButton",
            command=self.show_package_info
        )
        self.info_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.uninstall_btn = ttk.Button(
            actions_frame,
            text="🗑️ Удалить пакет",
            style="Danger.TButton",
            command=self.uninstall_selected_package
        )
        self.uninstall_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.uninstall_with_deps_btn = ttk.Button(
            actions_frame,
            text="🗑️🗑️ Удалить с зависимостями",
            style="Danger.TButton",
            command=self.uninstall_with_dependencies
        )
        self.uninstall_with_deps_btn.pack(fill=tk.X)
        
        # Status bar
        self.status_bar = tk.Label(
            self.root,
            text="Готов к работе",
            font=('Segoe UI', 9),
            bg=self.COLORS['bg_tertiary'],
            fg=self.COLORS['text_secondary'],
            anchor=tk.W,
            padx=20,
            pady=5
        )
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    
    def load_packages(self):
        """Загружает список пакетов"""
        self.set_status("⏳ Загрузка списка пакетов...")
        
        def load():
            self.packages = self.pip_manager.get_installed_packages()
            self.filtered_packages = self.packages.copy()
            
            # Загружаем деревья pipdeptree
            if self.pipdeptree_available:
                success, tree_json = self.pip_manager.get_package_tree()
                if success:
                    self.deptree_data = parse_deptree_json(tree_json)
                
                success, reverse_json = self.pip_manager.get_reverse_tree()
                if success:
                    self.reverse_deptree_data = parse_deptree_json(reverse_json)
            
            self.root.after(0, self.update_treeview)
            self.root.after(0, lambda: self.set_status(f"✅ Загружено {len(self.packages)} пакетов"))
        
        threading.Thread(target=load, daemon=True).start()
    
    def update_treeview(self):
        """Обновляет дерево пакетов"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for pkg in self.filtered_packages:
            self.tree.insert('', tk.END, values=(pkg[0], pkg[1]), tags=(pkg[0],))
        
        self.count_label.config(
            text=f"Пакетов: {len(self.filtered_packages)} из {len(self.packages)}"
        )
    
    def on_search(self, event=None):
        """Фильтрация пакетов при поиске"""
        query = self.search_entry.get().lower().strip()
        
        if not query:
            self.filtered_packages = self.packages.copy()
        else:
            self.filtered_packages = [
                pkg for pkg in self.packages
                if query in pkg[0].lower() or query in pkg[1].lower()
            ]
        
        self.update_treeview()
    
    def on_package_select(self, event=None):
        """Обработка выбора пакета"""
        selection = self.tree.selection()
        if not selection:
            return
        
        values = self.tree.item(selection[0])['values']
        package_name = values[0]
        
        self.selected_package = next(
            (p for p in self.packages if p[0] == package_name),
            None
        )
        
        if self.selected_package:
            self.update_package_info()
    
    def update_package_info(self):
        """Обновляет информацию о выбранном пакете"""
        if not self.selected_package:
            return
        
        self.selected_name_label.config(
            text=f"📦 {self.selected_package[0]}",
            fg=self.COLORS['text_primary']
        )
        
        self.update_deptree_view()
    
    def on_mode_change(self):
        """Обработка смены режима отображения"""
        self.update_deptree_view()
    
    def update_deptree_view(self):
        """Обновляет представление дерева зависимостей"""
        if not self.selected_package:
            return
        
        pkg_name = self.selected_package[0]
        mode = self.mode_var.get()
        
        if not self.pipdeptree_available:
            self.deptree_text.config(state='normal')
            self.deptree_text.delete('1.0', tk.END)
            self.deptree_text.insert('1.0', '⚠️ pipdeptree не установлен\n\nИспользуйте базовую информацию')
            self.deptree_text.config(state='disabled')
            return
        
        data = self.reverse_deptree_data if mode == "reverse" else self.deptree_data
        tree = build_dependency_tree(data, pkg_name)
        
        self.deptree_text.config(state='normal')
        self.deptree_text.delete('1.0', tk.END)
        
        if tree:
            title = "📤 Пакеты, зависящие от этого" if mode == "reverse" else "📥 Зависимости"
            self.deptree_text.insert('1.0', f"🌳 {title}\n\n")
            
            formatted = self._format_deptree(tree, mode == "reverse")
            self.deptree_text.insert(tk.END, formatted)
        else:
            mode_text = "зависят от" if mode == "reverse" else "требует"
            self.deptree_text.insert('1.0', f'🌳 Нет пакетов, которые {mode_text} "{pkg_name}"')
        
        self.deptree_text.config(state='disabled')
    
    def _format_deptree(self, tree: Dict, is_reverse: bool = False) -> str:
        """Форматирует данные дерева для отображения"""
        lines = []
        
        def format_node(node: Dict, indent: int = 0, is_last: bool = True):
            prefix = "    " * indent
            branch = "└── " if is_last else "├── "
            
            name = node.get('package_name', 'unknown')
            version = node.get('installed_version', '?')
            lines.append(f"{prefix}{branch}📦 {name} == {version}")
            
            deps = node.get('dependencies', [])
            for i, dep in enumerate(deps):
                is_child_last = i == len(deps) - 1
                format_node(dep, indent + 1, is_child_last)
        
        # Главный пакет
        main_name = tree.get('package_name', '')
        main_version = tree.get('installed_version', '?')
        lines.append(f"📦 {main_name} == {main_version}")
        
        # Зависимости
        deps = tree.get('dependencies', [])
        if deps:
            if is_reverse:
                lines.append("  └── Зависят от этого пакета:")
                lines.append("")
                for i, dep in enumerate(deps):
                    format_node(dep, 1, i == len(deps) - 1)
            else:
                lines.append("  └── Зависит от:")
                lines.append("")
                for i, dep in enumerate(deps):
                    format_node(dep, 1, i == len(deps) - 1)
        else:
            mode_text = "Нет пакетов, зависящих от этого" if is_reverse else "Нет зависимостей"
            lines.append(f"  └── {mode_text}")
        
        return '\n'.join(lines)
    
    def show_dependency_tree(self):
        """Показывает полное дерево зависимостей в новом окне"""
        if not self.selected_package:
            messagebox.showwarning("Внимание", "Сначала выберите пакет")
            return
        
        if not self.pipdeptree_available:
            messagebox.showwarning("Внимание", "Для этой функции требуется pipdeptree")
            return
        
        pkg_name = self.selected_package[0]
        mode = self.mode_var.get()
        mode_text = "зависят от" if mode == "reverse" else "требует"
        title = f"🌳 Дерево: {pkg_name}"
        
        # Получаем данные
        data = self.reverse_deptree_data if mode == "reverse" else self.deptree_data
        tree = build_dependency_tree(data, pkg_name)
        
        # Формируем текст
        lines = [f"📦 Пакет: {pkg_name}"]
        lines.append("=" * 60)
        
        if tree:
            lines.append("")
            lines.append(self._format_deptree(tree, mode == "reverse"))
        else:
            lines.append(f"\nНет пакетов, которые {mode_text} этот пакет")
        
        content = '\n'.join(lines)
        
        # Показываем в новом окне
        self.show_info_window(title, content)
    
    def show_package_info(self):
        """Показывает полную информацию о пакете"""
        if not self.selected_package:
            messagebox.showwarning("Внимание", "Сначала выберите пакет")
            return
        
        pkg_name = self.selected_package[0]
        success, output = self.pip_manager.get_package_info(pkg_name)
        
        if success:
            self.show_info_window(f"ℹ️ Информация: {pkg_name}", output)
        else:
            messagebox.showerror("Ошибка", f"Не удалось получить информацию:\n{output}")
    
    def show_info_window(self, title: str, content: str):
        """Показывает окно с информацией"""
        info_win = tk.Toplevel(self.root)
        info_win.title(title)
        info_win.geometry("700x600")
        info_win.configure(bg=self.COLORS['bg_primary'])
        info_win.transient(self.root)
        info_win.grab_set()
        
        info_win.update_idletasks()
        x = (info_win.winfo_screenwidth() // 2) - 350
        y = (info_win.winfo_screenheight() // 2) - 300
        info_win.geometry(f"700x600+{x}+{y}")
        
        header = tk.Label(
            info_win,
            text=title,
            font=('Segoe UI', 14, 'bold'),
            bg=self.COLORS['bg_tertiary'],
            fg=self.COLORS['text_primary'],
            padx=15,
            pady=10
        )
        header.pack(fill=tk.X)
        
        text = scrolledtext.ScrolledText(
            info_win,
            font=('Consolas', 10),
            bg=self.COLORS['bg_secondary'],
            fg=self.COLORS['text_primary'],
            insertbackground=self.COLORS['text_primary'],
            relief=tk.FLAT,
            padx=15,
            pady=15
        )
        text.pack(fill=tk.BOTH, expand=True)
        text.insert('1.0', content)
        text.config(state='disabled')
        
        close_btn = tk.Button(
            info_win,
            text="Закрыть",
            font=('Segoe UI', 10),
            bg=self.COLORS['accent'],
            fg=self.COLORS['text_primary'],
            activebackground=self.COLORS['accent_hover'],
            padx=30,
            pady=10,
            cursor='hand2',
            command=info_win.destroy
        )
        close_btn.pack(pady=10)
    
    def uninstall_selected_package(self):
        """Удаляет выбранный пакет"""
        if not self.selected_package:
            messagebox.showwarning("Внимание", "Сначала выберите пакет")
            return
        
        pkg_name = self.selected_package[0]
        pkg_version = self.selected_package[1]
        
        # Проверяем обратные зависимости
        reverse_data = self.reverse_deptree_data
        tree = build_dependency_tree(reverse_data, pkg_name)
        
        dependents = []
        if tree and 'dependencies' in tree:
            dependents = [d['package_name'] for d in tree['dependencies']]
        
        message = f"Удалить пакет '{pkg_name}' версии {pkg_version}?"
        
        if dependents:
            message += f"\n\n⚠️ Внимание! От этого пакета зависят:\n"
            for d in dependents[:10]:  # Ограничиваем вывод
                message += f"  • {d}\n"
            if len(dependents) > 10:
                message += f"  ... и ещё {len(dependents) - 10} пакетов"
        
        if messagebox.askyesno("Подтверждение", message):
            self.set_status(f"⏳ Удаление {pkg_name}...")
            
            def uninstall():
                success, output = self.pip_manager.uninstall_package(pkg_name)
                
                def show_result():
                    if success:
                        messagebox.showinfo("Успех", f"✅ Пакет '{pkg_name}' успешно удалён")
                        self.selected_package = None
                        self.load_packages()
                    else:
                        messagebox.showerror("Ошибка", f"Не удалось удалить пакет:\n{output}")
                    
                    self.set_status("Готов к работе" if success else "❌ Ошибка удаления")
                
                self.root.after(0, show_result)
            
            threading.Thread(target=uninstall, daemon=True).start()
    
    def uninstall_with_dependencies(self):
        """Удаляет пакет и его неиспользуемые зависимости"""
        if not self.selected_package:
            messagebox.showwarning("Внимание", "Сначала выберите пакет")
            return
        
        pkg_name = self.selected_package[0]
        
        message = (
            f"⚠️ Это расширенное удаление!\n\n"
            f"Будет удалён пакет '{pkg_name}' "
            f"и все автоматически установленные зависимости,\n"
            f"которые больше не нужны другим пакетам.\n\n"
            f"Продолжить?"
        )
        
        if messagebox.askyesno("Расширенное удаление", message):
            self.set_status(f"⏳ Расширенное удаление {pkg_name}...")
            
            def uninstall():
                success, output = self.pip_manager.uninstall_package(pkg_name)
                
                if success:
                    subprocess.run(
                        [sys.executable, '-m', 'pip', 'autoremove', '-y'],
                        capture_output=True
                    )
                
                def show_result():
                    if success:
                        messagebox.showinfo(
                            "Успех",
                            f"✅ Пакет '{pkg_name}' и\nнеиспользуемые зависимости удалены"
                        )
                        self.selected_package = None
                        self.load_packages()
                    else:
                        messagebox.showerror("Ошибка", f"Не удалось удалить пакет:\n{output}")
                    
                    self.set_status("Готов к работе" if success else "❌ Ошибка удаления")
                
                self.root.after(0, show_result)
            
            threading.Thread(target=uninstall, daemon=True).start()
    
    def sort_tree(self, column: str):
        """Сортирует дерево по столбцу"""
        reverse = getattr(self, f'_sort_reverse_{column}', False)
        
        if column == 'name':
            self.filtered_packages.sort(
                key=lambda x: x[0].lower(),
                reverse=reverse
            )
        elif column == 'version':
            self.filtered_packages.sort(
                key=lambda x: x[1].lower(),
                reverse=reverse
            )
        
        setattr(self, f'_sort_reverse_{column}', not reverse)
        self.update_treeview()
    
    def set_status(self, text: str):
        """Устанавливает текст статус-бара"""
        self.status_bar.config(text=text)


def main():
    """Точка входа"""
    root = tk.Tk()
    app = PackageManagerGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
