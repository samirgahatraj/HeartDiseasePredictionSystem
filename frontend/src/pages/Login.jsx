import { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";


function Login(){

const navigate = useNavigate();


const [form,setForm] = useState({

email:"",
password:""

});



const handleChange=(e)=>{

setForm({

...form,

[e.target.name]:e.target.value

});

};



const loginUser=async()=>{


try{


const response = await axios.post(

"http://127.0.0.1:5000/login",

form

);



alert(response.data.message);



localStorage.setItem(
"user_id",
response.data.user_id
);



localStorage.setItem(
"name",
response.data.name
);



navigate("/dashboard");



}

catch(error){

alert("Invalid email or password");

}



};



return(

<div className="container mt-5">


<div className="row justify-content-center">


<div className="col-md-5">


<div className="card shadow p-4">


<h2 className="text-center mb-4">

❤️ Heart Disease AI

</h2>


<h4 className="text-center">

Login

</h4>



<input

className="form-control mb-3"

name="email"

placeholder="Email"

onChange={handleChange}

/>



<input

className="form-control mb-3"

type="password"

name="password"

placeholder="Password"

onChange={handleChange}

/>




<button

className="btn btn-primary w-100"

onClick={loginUser}

>

Login

</button>



<button

className="btn btn-link w-100 mt-2"

onClick={()=>navigate("/register")}

>

Create New Account

</button>



</div>


</div>


</div>


</div>


);


}


export default Login;