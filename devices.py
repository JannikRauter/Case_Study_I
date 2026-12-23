<<<<<<< HEAD
import os

from tinydb import TinyDB, Query
from serializer import serializer


class Device():
    # Class variable that is shared between all instances of the class
    db_connector = TinyDB(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.json'), storage=serializer).table('devices')

    # Constructor
    def __init__(self, device_name : str, managed_by_user_id : str):
        self.device_name = device_name
        # The user id of the user that manages the device
        # We don't store the user object itself, but only the id (as a key)
        self.managed_by_user_id = managed_by_user_id
        self.is_active = True
        
    # String representation of the class
    def __str__(self):
        return f'Device (Object) {self.device_name} ({self.managed_by_user_id})'

    # String representation of the class
    def __repr__(self):
        return self.__str__()
    
    def store_data(self):
        print("Storing data...")
        # Check if the device already exists in the database
        DeviceQuery = Query()
        result = self.db_connector.search(DeviceQuery.device_name == self.device_name)
        if result:
            # Update the existing record with the current instance's data
            result = self.db_connector.update(self.__dict__, doc_ids=[result[0].doc_id])
            print("Data updated.")
        else:
            # If the device doesn't exist, insert a new record
            self.db_connector.insert(self.__dict__)
            print("Data inserted.")
    
    def delete(self):
        print("Deleting data...")
        # Check if the device exists in the database
        DeviceQuery = Query()
        result = self.db_connector.search(DeviceQuery.device_name == self.device_name)
        if result:
            # Delete the record from the database
            self.db_connector.remove(doc_ids=[result[0].doc_id])
            print("Data deleted.")
        else:
            print("Data not found.")

    def set_managed_by_user_id(self, managed_by_user_id: str):
        """Expects `managed_by_user_id` to be a valid user id that exists in the database."""
        self.managed_by_user_id = managed_by_user_id

    # Class method that can be called without an instance of the class to construct an instance of the class
    @classmethod
    def find_by_attribute(cls, by_attribute: str, attribute_value: str, num_to_return=1):
        # Load data from the database and create an instance of the Device class
        DeviceQuery = Query()
        result = cls.db_connector.search(DeviceQuery[by_attribute] == attribute_value)

        if result:
            data = result[:num_to_return]
            device_results = [cls(d['device_name'], d['managed_by_user_id']) for d in data]
            return device_results if num_to_return > 1 else device_results[0]
        else:
            return None

    @classmethod
    def find_all(cls) -> list:
        # Load all data from the database and create instances of the Device class
        devices = []
        for device_data in Device.db_connector.all():
            devices.append(Device(device_data['device_name'], device_data['managed_by_user_id']))
        return devices



    

if __name__ == "__main__":
    # Create a device
    device1 = Device("Device1", "one@mci.edu")
    device2 = Device("Device2", "two@mci.edu") 
    device3 = Device("Device3", "two@mci.edu") 
    device4 = Device("Device4", "two@mci.edu") 
    device1.store_data()
    device2.store_data()
    device3.store_data()
    device4.store_data()
    device5 = Device("Device3", "four@mci.edu") 
    device5.store_data()

    #loaded_device = Device.find_by_attribute("device_name", "Device2")
    loaded_device = Device.find_by_attribute("managed_by_user_id", "two@mci.edu")
    if loaded_device:
        print(f"Loaded Device: {loaded_device}")
    else:
        print("Device not found.")

    devices = Device.find_all()
    print("All devices:")
    for device in devices:
        print(device)

    
=======
from __future__ import annotations
from typing import Any, Optional
import uuid
from serializable import Serializable
from datetime import date


class Device(Serializable):
    table_name = "devices"

    def __init__(
        self,
        device_name: str,
        managed_by_user_id: str,
        is_active: bool = True,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(id=id or str(uuid.uuid4()))
        self.device_name = device_name
        self.managed_by_user_id = managed_by_user_id
        self.is_active = is_active

    def set_managed_by_user_id(self, user_id: str) -> None:
        self.managed_by_user_id = user_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_name": self.device_name,
            "managed_by_user_id": self.managed_by_user_id,
            "is_active": self.is_active,
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> Device:
        return cls(
            id=data.get("id") or data["device_name"],
            device_name=data["device_name"],
            managed_by_user_id=data["managed_by_user_id"],
            is_active=data.get("is_active", True),
        )

    def store_data(
        self,
        ensure_maintenance_plan: bool = True,
        first_maintenance: Optional[date] = None,
        interval_days: int = 90,
        cost_per_maintenance: float = 0.0,
        end_of_life: Optional[date] = date(2028, 12, 31),
    ) -> None:
        super().store_data()
        if ensure_maintenance_plan:
            from maintenance import MaintenanceService

            MaintenanceService.ensure_plan_for_device(
                device_id=self.device_name,
                first_maintenance=first_maintenance or date.today(),
                interval_days=interval_days,
                cost_per_maintenance=cost_per_maintenance,
                end_of_life=end_of_life,
            )

    @classmethod
    def ensure_seeded(cls) -> list["Device"]:
        existing = cls.find_all()
        if existing:
            return existing

        from maintenance import MaintenanceService

        seed = [
            cls("3D-Drucker", "max.mustermann@mci.edu"),
            cls("Laser-Cutter", "anna.muster@mci.edu"),
        ]
        for dev in seed:
            dev.store_data()
            MaintenanceService.ensure_plan_for_device(
                device_id=dev.device_name,
                first_maintenance=date.today(),
                interval_days=90,
                cost_per_maintenance=0.0,
                end_of_life=date(2028, 12, 31),
            )
        return cls.find_all()


    def __str__(self) -> str:
            return f"{self.device_name} ({self.id})"
    
    def __repr__(self) -> str:
        return (
            f"Device(id={self.id!r}, device_name={self.device_name!r}, "
            f"managed_by_user_id={self.managed_by_user_id!r}, is_active={self.is_active!r})"
        )
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
