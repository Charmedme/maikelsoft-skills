# Notities: back-up van de orderdatabase terugzetten

Losse notities van het platformteam. Nog geen echte handleiding.

- De back-ups staan in een S3-bucket. De naam weet ik niet meer, die staat ergens in de Terraform-code.
- Downloaden: `aws s3 cp s3://<bucket>/orders/<datum>.dump ./orders.dump`
- Eerst de exportjob stoppen, anders zet hij locks op de tabellen: `systemctl stop orders-export`
- Terugzetten: `pg_restore --clean --if-exists -d orders orders.dump`
- LET OP: `--clean` gooit eerst alle tabellen in de database orders weg. Alles wat na de back-up is besteld, is daarna weg. Maak daarom eerst een dump van de huidige database: `pg_dump -Fc orders > voor-restore.dump`
- Controleren: `psql -d orders -c "select count(*) from orders;"` moet ongeveer het aantal orders van de back-up geven.
- Daarna de exportjob weer starten: `systemctl start orders-export`
