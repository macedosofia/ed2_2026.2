import os
import secrets
from pathlib import Path

from flask import Flask

from globalsim.persistence.network_json import load_network

from globalsim.routes.clients import blueprint as clients_blueprint
from globalsim.routes.connectivity import blueprint as connectivity_blueprint
from globalsim.routes.countries import blueprint as countries_blueprint
from globalsim.routes.network import blueprint as network_blueprint
from globalsim.routes.network_expansion import blueprint as network_expansion_blueprint
from globalsim.routes.trip_planner import create_trip_planner_blueprint

from globalsim.services.clients import ClientService
from globalsim.services.connectivity import ConnectivityService
from globalsim.services.countries import CountryService
from globalsim.services.network_expansion import NetworkExpansionService
from globalsim.services.packages import PackageService
from globalsim.services.trip_planner import TripPlannerService


def create_app(config=None):
    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        COUNTRIES_PATH=Path(__file__).parent / "data" / "countries.json",
        CLIENTS_PATH=Path(__file__).parent / "data" / "clients.json",
        PACKAGES_PATH=Path(__file__).parent / "data" / "packages.json",
        NETWORK_PATH=Path(__file__).parent / "data" / "network.json",
    )

    if config:
        app.config.update(config)

    app.extensions["countries"] = CountryService(
        app.config["COUNTRIES_PATH"]
    )

    app.extensions["clients"] = ClientService(
        app.config["CLIENTS_PATH"]
    )

    app.extensions["packages"] = PackageService(
        app.config["PACKAGES_PATH"]
    )

    app.extensions["graph"] = load_network(
        app.config["NETWORK_PATH"]
    )

    app.extensions["network_expansion"] = NetworkExpansionService(
        app.extensions["graph"]
    )

    app.extensions["connectivity"] = ConnectivityService(
        client_service=app.extensions["clients"],
        country_service=app.extensions["countries"],
        package_service=app.extensions["packages"],
        graph=app.extensions["graph"],
    )

    app.extensions["trip_planner"] = TripPlannerService(
        country_service=app.extensions["countries"],
        package_service=app.extensions["packages"],
        client_service=app.extensions["clients"],
    )

    app.register_blueprint(countries_blueprint)
    app.register_blueprint(clients_blueprint)
    app.register_blueprint(network_blueprint)
    app.register_blueprint(network_expansion_blueprint)
    app.register_blueprint(connectivity_blueprint)

    app.register_blueprint(
        create_trip_planner_blueprint(
            app.extensions["trip_planner"]
        )
    )

    return app


if __name__ == "__main__":
    create_app().run()
