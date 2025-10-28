import os
import subprocess
import time
import json
import shutil
import argparse
from datetime import datetime

# =========================================
# ARGUMENTOS DEL SCRIPT
# =========================================
parser = argparse.ArgumentParser(description="Automatización Fullstack .NET + React")
parser.add_argument("--repo", help="URL del repositorio GitHub remoto (opcional)")
args = parser.parse_args()

# =========================================
# CONFIGURACIÓN GENERAL
# =========================================
backend_name = "backend"
frontend_name = "frontend"
connection_string = (
    "Server=localhost;Database=ProductosDB;Trusted_Connection=True;TrustServerCertificate=True;"
)
backend_port = 5000
frontend_port = 3000
log_file = "setup.log"


def log(msg):
    """Escribe mensaje en consola y archivo de log"""
    print(msg)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")


def run_cmd(cmd, cwd=None):
    log(f"\n🚀 Ejecutando: {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd)
    if result.returncode != 0:
        log(f"❌ Error ejecutando: {cmd}")
        raise Exception(f"Error ejecutando: {cmd}")


# Limpia log anterior
if os.path.exists(log_file):
    os.remove(log_file)

log("🧩 Iniciando automatización completa...")

# =========================================
# BACKEND .NET 8
# =========================================
log("🎯 Creando backend .NET 8...")

if not os.path.exists(backend_name):
    run_cmd(f"dotnet new webapi -n {backend_name}")

# Instalar paquetes EF Core
run_cmd("dotnet add package Microsoft.EntityFrameworkCore.SqlServer", backend_name)
run_cmd("dotnet add package Microsoft.EntityFrameworkCore.Tools", backend_name)
run_cmd("dotnet add package Microsoft.EntityFrameworkCore.Design", backend_name)

# Crear carpetas
os.makedirs(f"{backend_name}/Models", exist_ok=True)
os.makedirs(f"{backend_name}/Data", exist_ok=True)
os.makedirs(f"{backend_name}/Controllers", exist_ok=True)

# Modelo Producto.cs
producto_cs = """using System.ComponentModel.DataAnnotations;

namespace backend.Models
{
    public class Producto
    {
        public int Id { get; set; }

        [Required]
        public string Nombre { get; set; } = string.Empty;

        [Required]
        public string Tipo { get; set; } = string.Empty;

        public decimal Precio { get; set; }
    }
}
"""
with open(f"{backend_name}/Models/Producto.cs", "w", encoding="utf-8") as f:
    f.write(producto_cs)

# DbContext
dbcontext_cs = """using Microsoft.EntityFrameworkCore;
using backend.Models;

namespace backend.Data
{
    public class AppDbContext : DbContext
    {
        public AppDbContext(DbContextOptions<AppDbContext> options) : base(options) { }

        public DbSet<Producto> Productos { get; set; }
    }
}
"""
with open(f"{backend_name}/Data/AppDbContext.cs", "w", encoding="utf-8") as f:
    f.write(dbcontext_cs)

# Controller CRUD
controller_cs = """using Microsoft.AspNetCore.Mvc;
using backend.Data;
using backend.Models;
using Microsoft.EntityFrameworkCore;

namespace backend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    public class ProductosController : ControllerBase
    {
        private readonly AppDbContext _context;

        public ProductosController(AppDbContext context)
        {
            _context = context;
        }

        [HttpGet]
        public async Task<ActionResult<IEnumerable<Producto>>> GetProductos()
        {
            return await _context.Productos.ToListAsync();
        }

        [HttpPost]
        public async Task<ActionResult<Producto>> PostProducto(Producto producto)
        {
            _context.Productos.Add(producto);
            await _context.SaveChangesAsync();
            return CreatedAtAction(nameof(PostProducto), new { id = producto.Id }, producto);
        }

        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteProducto(int id)
        {
            var producto = await _context.Productos.FindAsync(id);
            if (producto == null) return NotFound();
            _context.Productos.Remove(producto);
            await _context.SaveChangesAsync();
            return NoContent();
        }
    }
}
"""
with open(f"{backend_name}/Controllers/ProductosController.cs", "w", encoding="utf-8") as f:
    f.write(controller_cs)

# appsettings.json
appsettings = {
    "ConnectionStrings": {"DefaultConnection": connection_string},
    "Logging": {"LogLevel": {"Default": "Information", "Microsoft.AspNetCore": "Warning"}},
    "AllowedHosts": "*",
}
with open(f"{backend_name}/appsettings.json", "w", encoding="utf-8") as f:
    json.dump(appsettings, f, indent=4)

# Program.cs
program_cs = f"""using backend.Data;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseSqlServer(builder.Configuration.GetConnectionString("DefaultConnection")));

builder.Services.AddCors(options =>
{{
    options.AddPolicy("AllowAll", policy =>
        policy.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod());
}});

var app = builder.Build();

app.UseCors("AllowAll");
app.MapControllers();

app.Run("http://localhost:{backend_port}");
"""
with open(f"{backend_name}/Program.cs", "w", encoding="utf-8") as f:
    f.write(program_cs)

# Migraciones
log("📦 Creando base de datos (EF migrations)...")
run_cmd("dotnet tool install --global dotnet-ef")
os.environ["PATH"] += os.pathsep + os.path.expanduser("~/.dotnet/tools")
run_cmd("dotnet ef migrations add InitialCreate", backend_name)
run_cmd("dotnet ef database update", backend_name)

# =========================================
# FRONTEND REACT
# =========================================
log("🎨 Creando frontend React...")

if not os.path.exists(frontend_name):
    run_cmd(f"npx create-react-app {frontend_name} --template typescript")

run_cmd("npm install axios", frontend_name)

# Proxy setup
package_path = f"{frontend_name}/package.json"
with open(package_path, "r", encoding="utf-8") as f:
    package_json = json.load(f)
package_json["proxy"] = f"http://localhost:{backend_port}"
with open(package_path, "w", encoding="utf-8") as f:
    json.dump(package_json, f, indent=2)

# Componentes
os.makedirs(f"{frontend_name}/src/components", exist_ok=True)

app_tsx = """import React from 'react';
import './App.css';
import ProductoForm from './components/ProductoForm';
import ProductoTable from './components/ProductoTable';

function App() {
  return (
    <div className="App">
      <h1>Gestión de Productos</h1>
      <ProductoForm />
      <ProductoTable />
    </div>
  );
}

export default App;
"""
with open(f"{frontend_name}/src/App.tsx", "w", encoding="utf-8") as f:
    f.write(app_tsx)

form_tsx = """import React, { useState } from 'react';
import axios from 'axios';

const ProductoForm = () => {
  const [nombre, setNombre] = useState('');
  const [tipo, setTipo] = useState('');
  const [precio, setPrecio] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await axios.post('/api/productos', { nombre, tipo, precio: parseFloat(precio) });
    window.location.reload();
  };

  return (
    <form onSubmit={handleSubmit} className="form">
      <input placeholder="Nombre" value={nombre} onChange={e => setNombre(e.target.value)} required />
      <input placeholder="Tipo" value={tipo} onChange={e => setTipo(e.target.value)} required />
      <input placeholder="Precio" type="number" value={precio} onChange={e => setPrecio(e.target.value)} required />
      <button type="submit">Agregar</button>
    </form>
  );
};

export default ProductoForm;
"""
with open(f"{frontend_name}/src/components/ProductoForm.tsx", "w", encoding="utf-8") as f:
    f.write(form_tsx)

table_tsx = """import React, { useEffect, useState } from 'react';
import axios from 'axios';

interface Producto {
  id: number;
  nombre: string;
  tipo: string;
  precio: number;
}

const ProductoTable = () => {
  const [productos, setProductos] = useState<Producto[]>([]);

  useEffect(() => {
    axios.get('/api/productos').then(res => setProductos(res.data));
  }, []);

  return (
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Nombre</th>
          <th>Tipo</th>
          <th>Precio</th>
        </tr>
      </thead>
      <tbody>
        {productos.map(p => (
          <tr key={p.id}>
            <td>{p.id}</td>
            <td>{p.nombre}</td>
            <td>{p.tipo}</td>
            <td>{p.precio}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};

export default ProductoTable;
"""
with open(f"{frontend_name}/src/components/ProductoTable.tsx", "w", encoding="utf-8") as f:
    f.write(table_tsx)

css = """body {
  font-family: Arial, sans-serif;
  margin: 30px;
  background-color: #f8f9fa;
}
h1 { color: #333; }
.form input { margin: 5px; padding: 5px; }
button { padding: 6px 12px; cursor: pointer; }
table { width: 100%; border-collapse: collapse; margin-top: 20px; }
th, td { border: 1px solid #ddd; padding: 8px; }
th { background-color: #eee; }
"""
with open(f"{frontend_name}/src/App.css", "w", encoding="utf-8") as f:
    f.write(css)

# =========================================
# .GITIGNORE + REPOSITORIO
# =========================================
gitignore = """# .NET
bin/
obj/
*.db
*.sqlite
*.user

# Node
node_modules/
build/
dist/
*.log

# Python
__pycache__/
*.pyc

# Misc
.env
.DS_Store
.vscode/
"""
with open(".gitignore", "w", encoding="utf-8") as f:
    f.write(gitignore)

# =====================================
# CREAR PIPELINE DE CI/CD (GitHub Actions)
# =====================================
print("\n⚙️  Creando pipeline CI/CD para GitHub Actions...")

ci_dir = os.path.join(".github", "workflows")
os.makedirs(ci_dir, exist_ok=True)

ci_content = """name: CI - Build & Test Fullstack App

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    name: Build & Test Backend + Frontend
    runs-on: ubuntu-latest

    steps:
      # 1️⃣ Clonar el repo
      - name: Checkout code
        uses: actions/checkout@v4

      # 2️⃣ Instalar .NET 8
      - name: Setup .NET 8 SDK
        uses: actions/setup-dotnet@v4
        with:
          dotnet-version: '8.0.x'

      # 3️⃣ Restaurar dependencias y compilar backend
      - name: Restore and build backend
        working-directory: ./backend
        run: |
          dotnet restore
          dotnet build --configuration Release

      # 4️⃣ Ejecutar tests (si existen)
      - name: Run backend tests
        working-directory: ./backend
        run: |
          if [ -d "Tests" ]; then
            dotnet test --no-build --verbosity normal
          else
            echo "No hay tests definidos. Saltando paso..."
          fi

      # 5️⃣ Instalar Node y compilar frontend
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install dependencies & build frontend
        working-directory: ./frontend
        run: |
          npm ci
          npm run build

      # 6️⃣ (Opcional) Publicar artefactos de build
      - name: Upload build artifacts
        if: success()
        uses: actions/upload-artifact@v4
        with:
          name: build-output
          path: |
            backend/bin/Release/
            frontend/build/
"""

ci_path = os.path.join(ci_dir, "ci.yml")
with open(ci_path, "w", encoding="utf-8") as f:
    f.write(ci_content)

print(f"✅ Archivo CI/CD creado en: {ci_path}")

# Inicializar repo
if args.repo:
    log("\n📦 Subiendo proyecto a GitHub...")
    run_cmd("git init")
    run_cmd("git add .")
    run_cmd('git commit -m "Versión inicial: proyecto autogenerado"')
    run_cmd("git branch -M main")
    try:
        run_cmd(f"git remote add origin {args.repo}")
    except:
        log("ℹ️ Remote 'origin' ya existía, actualizando URL...")
        run_cmd(f"git remote set-url origin {args.repo}")
    run_cmd("git push -u origin main")

# =========================================
# EJECUTAR SERVIDORES
# =========================================
log("🚀 Iniciando backend y frontend...")
subprocess.Popen("dotnet run", shell=True, cwd=backend_name)
time.sleep(5)
subprocess.Popen("npm start", shell=True, cwd=frontend_name)

log("✅ Proyecto creado, configurado y corriendo correctamente.")
log(f"🌐 Frontend: http://localhost:{frontend_port}")
log(f"🧩 Backend: http://localhost:{backend_port}/api/productos")