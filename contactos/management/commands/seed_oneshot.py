from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from contactos.models import Contacto


class Command(BaseCommand):
    help = 'Pobla la base de datos con usuarios y contactos temáticos de OneShot para pruebas.'

    def handle(self, *args, **options):
        # 1. Crear usuarios de prueba
        user_niko, created = User.objects.get_or_create(
            username='niko',
            defaults={
                'email': 'niko@oneshot.world',
                'is_staff': True,
                'is_superuser': False,
            }
        )
        if created:
            user_niko.set_password('TheWorldMachine123!')
            user_niko.save()
            self.stdout.write(self.style.SUCCESS('Usuario "niko" creado (pass: TheWorldMachine123!).'))
        else:
            user_niko.set_password('TheWorldMachine123!')
            user_niko.save()
            self.stdout.write('Usuario "niko" ya existía, contraseña actualizada.')

        admin_user, created_admin = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@oneshot.world',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created_admin:
            admin_user.set_password('admin1234')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('Superusuario "admin" creado (pass: admin1234).'))

        # 2. Contactos temáticos
        contactos_data = [
            {
                'nombre': 'Niko el Mesías',
                'telefono': '+56 9 1111 2222',
                'correo': 'niko@oneshot.world',
                'direccion': 'La Torre del Sol, Núcleo Central',
            },
            {
                'nombre': 'Prophetbot',
                'telefono': '+56 9 3333 4444',
                'correo': 'prophetbot@thebarrens.net',
                'direccion': 'Muelles de Fosfato, Los Páramos (The Barrens)',
            },
            {
                'nombre': 'Silver la Ingeniera',
                'telefono': '+56 9 5555 6666',
                'correo': 'silver.engineer@outlook.com',
                'direccion': 'Mina de Ámbar, Sector 2, Los Páramos',
            },
            {
                'nombre': 'Alula',
                'telefono': '+56 9 7777 8888',
                'correo': 'alula@ruins.world',
                'direccion': 'Santuario de los Árboles, El Valle (The Glen)',
            },
            {
                'nombre': 'Calamus',
                'telefono': '+56 9 8888 9999',
                'correo': 'calamus@gmail.com',
                'direccion': 'Casa del Árbol Antiguo, El Valle',
            },
            {
                'nombre': 'Cedric el Piloto',
                'telefono': '+56 9 9999 0000',
                'correo': 'cedric.flight@inacap.cl',
                'direccion': 'Hangar de la Máquina Voladora, Azoteas del Refugio',
            },
            {
                'nombre': 'Dra. Kip Silverpoint',
                'telefono': '+56 9 2222 3333',
                'correo': 'kip.research@inacap.cl',
                'direccion': 'Laboratorio de Robots, Biblioteca del Refugio',
            },
            {
                'nombre': 'George Bibliotecaria',
                'telefono': '+56 9 4444 5555',
                'correo': 'george.librarian@gmail.com',
                'direccion': 'Gran Archivo del Refugio, Sector Oeste',
            },
            {
                'nombre': 'Plight Farolero',
                'telefono': '+56 9 6666 7777',
                'correo': 'plight.lamplighter@outlook.com',
                'direccion': 'Distrito de los Faroles de Fósforo, El Refugio',
            },
        ]

        creados = 0
        for data in contactos_data:
            contacto, created = Contacto.objects.get_or_create(
                correo=data['correo'],
                defaults=data
            )
            if created:
                creados += 1

        self.stdout.write(self.style.SUCCESS(f'Base de datos sembrada con éxito: {creados} contactos nuevos.'))
