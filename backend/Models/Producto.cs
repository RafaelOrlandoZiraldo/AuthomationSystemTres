using System.ComponentModel.DataAnnotations;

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
